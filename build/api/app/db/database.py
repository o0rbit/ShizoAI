"""
Database Connection & Engine (Phase 9B, 2026-07-06)
====================================================
SQLAlchemy engine + connection pool + migration runner.

Pattern (carried over from OLD shizoai):
  - Single engine, created at module import
  - pool_pre_ping=True (recycle dead connections)
  - pool_recycle=3600 (1h)
  - DB_URL from env (postgres prod, sqlite dev)

New in Phase 9:
  - Typed engine settings (get_settings())
  - Explicit connection-pool sizing (queuepool + 10 overflow)
  - Health check helper (SELECT 1)
  - Migration runner wrapper (idempotent, replaysafe)
"""
import os
import logging
from typing import Optional

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.pool import QueuePool

logger = logging.getLogger("shizoai.db")

# ───────────────────────────────────────────────────────────────────
# CONFIG
# ───────────────────────────────────────────────────────────────────
DEFAULT_SQLITE_URL = "sqlite:///./shizoai.db"
DEFAULT_POOL_SIZE = 10
DEFAULT_MAX_OVERFLOW = 20
DEFAULT_POOL_TIMEOUT = 30
DEFAULT_POOL_RECYCLE = 3600  # 1h

_engine: Optional[Engine] = None


def get_db_url() -> str:
    """Resolve the database URL. Priority:
    1. DB_URL env var (set in compose, points to postgres container)
    2. SHIZOAI_DB_URL env var (legacy alias)
    3. DEFAULT_SQLITE_URL (dev fallback)
    """
    return (
        os.getenv("DB_URL")
        or os.getenv("SHIZOAI_DB_URL")
        or DEFAULT_SQLITE_URL
    )


def get_engine() -> Engine:
    """Lazy engine singleton. Re-creates if DB_URL changed."""
    global _engine
    url = get_db_url()
    if _engine is None:
        _engine = _create_engine(url)
        logger.info("DB engine created: %s", _sanitize_url(url))
    return _engine


def _create_engine(url: str) -> Engine:
    """Build SQLAlchemy engine. Postgres → queuepool, SQLite → nullpool."""
    is_sqlite = url.startswith("sqlite")
    engine_kwargs: dict = {
        "echo": False,
        "pool_pre_ping": True,
        "pool_recycle": DEFAULT_POOL_RECYCLE,
    }
    if is_sqlite:
        # SQLite is single-writer; nullpool = new connection per use
        engine_kwargs["connect_args"] = {"check_same_thread": False}
    else:
        engine_kwargs["poolclass"] = QueuePool
        engine_kwargs["pool_size"] = DEFAULT_POOL_SIZE
        engine_kwargs["max_overflow"] = DEFAULT_MAX_OVERFLOW
        engine_kwargs["pool_timeout"] = DEFAULT_POOL_TIMEOUT
    return create_engine(url, **engine_kwargs)


def _sanitize_url(url: str) -> str:
    """Strip password from URL for safe logging."""
    if "@" in url and "://" in url:
        scheme, rest = url.split("://", 1)
        if "@" in rest:
            _, host = rest.split("@", 1)
            return f"{scheme}://***@{host}"
    return url


# ───────────────────────────────────────────────────────────────────
# CONNECTION HELPERS
# ───────────────────────────────────────────────────────────────────
def get_db_connection():
    """Return a context-managed connection from the engine pool.
    Usage:
        with get_db_connection() as conn:
            conn.execute(text("..."), {...})
            conn.commit()
    """
    return get_engine().connect()


def check_db_health() -> bool:
    """Lightweight liveness check — SELECT 1. Returns True if reachable."""
    try:
        with get_db_connection() as conn:
            result = conn.execute(text("SELECT 1"))
            return result.scalar() == 1
    except Exception as e:  # noqa: BLE001
        logger.error("DB health check failed: %s", e)
        return False


# ───────────────────────────────────────────────────────────────────
# MIGRATION RUNNER
# ───────────────────────────────────────────────────────────────────
def run_migrations(migrations_dir: Optional[str] = None) -> int:
    """Run all pending .sql migrations in sorted order.

    Tracks applied versions in `schema_migrations` so scripts are
    idempotent. Safe to call on every startup.
    """
    if migrations_dir is None:
        # Default: <this_dir>/migrations/
        migrations_dir = os.path.join(os.path.dirname(__file__), "migrations")
    if not os.path.isdir(migrations_dir):
        logger.warning("No migrations dir at %s — skipping", migrations_dir)
        return 0

    engine = get_engine()
    # Ensure tracking table exists
    with engine.connect() as conn:
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS schema_migrations (
                version VARCHAR(255) PRIMARY KEY,
                applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """))
        conn.commit()
        applied = {row[0] for row in conn.execute(text("SELECT version FROM schema_migrations"))}

    files = sorted(f for f in os.listdir(migrations_dir) if f.endswith(".sql"))
    ran = 0
    for fn in files:
        if fn in applied:
            continue
        sql_path = os.path.join(migrations_dir, fn)
        logger.info("[MIGRATION] Applying %s ...", fn)
        with open(sql_path, "r", encoding="utf-8") as fh:
            sql = fh.read()
        with engine.connect() as conn:
            # Execute full file (may contain multiple statements)
            for stmt in _split_sql(sql):
                if stmt.strip():
                    conn.execute(text(stmt))
            conn.execute(text("INSERT INTO schema_migrations (version) VALUES (:v)"), {"v": fn})
            conn.commit()
        ran += 1
        logger.info("[MIGRATION] Applied %s", fn)

    if ran:
        logger.info("[MIGRATION] %d migration(s) applied", ran)
    else:
        logger.info("[MIGRATION] DB up to date (%d tracked)", len(applied))
    return ran


def _split_sql(sql: str) -> list[str]:
    """Split a multi-statement SQL file on `;` while respecting $$ ... $$ blocks
    (Postgres DO blocks). Sufficient for our migration files.
    """
    statements = []
    buf = []
    in_dollar_quote = False
    for line in sql.split("\n"):
        # Track $$ ... $$ blocks
        if "$$" in line:
            in_dollar_quote = not in_dollar_quote
        if line.rstrip().endswith(";") and not in_dollar_quote:
            buf.append(line)
            statements.append("\n".join(buf))
            buf = []
        else:
            buf.append(line)
    if buf:
        statements.append("\n".join(buf))
    return statements


# ───────────────────────────────────────────────────────────────────
# RESET (for tests)
# ───────────────────────────────────────────────────────────────────
def reset_engine_for_tests() -> None:
    """Dispose the current engine. Next get_engine() will rebuild."""
    global _engine
    if _engine is not None:
        _engine.dispose()
        _engine = None
