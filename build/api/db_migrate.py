import os
import logging
from sqlalchemy import text

logger = logging.getLogger("db_migrate")


def run_migrations(engine):
    """Run all pending .sql migration files in app/migrations/ in sorted order.

    Uses a `schema_migrations` tracking table so scripts are idempotent.
    Safe to call on every startup — already-applied versions are skipped.
    """
    migrations_dir = os.path.join(os.path.dirname(__file__), "migrations")
    if not os.path.isdir(migrations_dir):
        logger.warning("No migrations directory at %s — skipping", migrations_dir)
        return

    # Ensure tracking table exists
    with engine.connect() as conn:
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS schema_migrations (
                version VARCHAR(255) PRIMARY KEY,
                applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """))
        conn.commit()

        result = conn.execute(text("SELECT version FROM schema_migrations"))
        applied = {row[0] for row in result}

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
            conn.execute(text(sql))
            conn.execute(
                text("INSERT INTO schema_migrations (version) VALUES (:v)"),
                {"v": fn}
            )
            conn.commit()
        ran += 1
        logger.info("[MIGRATION] Applied %s", fn)

    if ran:
        logger.info("[MIGRATION] %d migration(s) applied", ran)
    else:
        logger.info("[MIGRATION] Database up to date (%d migrations tracked)", len(files))
