"""Inline data-parity hotfix applied at container start.

PHASE 24 (2026-07-24) — Race fix: run migrations FIRST, then wait for schema, then ensure system user.

  • Old version: wait_for_schema() → run_all_migrations() (reihenfolge kaputt)
    → bei cold-boot race blockte wait_for_schema 120s auf users tabelle die noch nicht da war
    → main.py lief noch nicht, also kam die users tabelle nie
    → seeds liefen VOR migrationen → relation does not exist

  • New version:
    1. run_all_migrations() — idempotent (IF EXISTS), kann jederzeit laufen
    2. wait_for_schema(timeout=30) — pollt bis users + tool_categories da sind
    3. ensure_system_user() — INSERT ON CONFLICT, geprüft mit SELECT
    4. Marker nur geschrieben wenn schema ready UND system user existiert
"""
import os
import sys
import time

# Insert /ShizoAI-Studio/api into the path so we can import db_migrate
API_DIR = "/ShizoAI-Studio/api"
if API_DIR not in sys.path:
    sys.path.insert(0, API_DIR)

DB_URL = os.environ.get(
    "DB_URL",
    "postgresql://shizoai:6c79fba4ce897b32b83d6959@o0rb-global-db:5432/shizoai",
)


def run_all_migrations():
    """Run every pending migration in /ShizoAI-Studio/api/migrations/*.sql.

    Idempotent: each migration file is gated by a `schema_migrations` row.
    Safe to call BEFORE main.py boots — the migration runner reads files
    from disk and uses raw SQL `CREATE TABLE IF NOT EXISTS` so multiple
    callers (this script + uvicorn import main) converge on the same schema.
    """
    try:
        from db_migrate import run_migrations
        run_migrations()
        print("[inline-data-parity] migrations applied", flush=True)
        return True
    except Exception as exc:
        print(f"[inline-data-parity] migration error: {exc}", file=sys.stderr, flush=True)
        return False


def wait_for_schema(timeout=30):
    """Poll the DB until both `users` and `tool_categories` tables exist.

    Returns True once the schema is ready, False on timeout.
    """
    import psycopg2
    deadline = time.time() + timeout
    attempt = 0
    while time.time() < deadline:
        attempt += 1
        try:
            conn = psycopg2.connect(DB_URL, connect_timeout=5)
            try:
                with conn.cursor() as cur:
                    cur.execute(
                        "SELECT 1 FROM information_schema.tables "
                        "WHERE table_schema = 'public' AND table_name = 'users'"
                    )
                    has_users = cur.fetchone() is not None
                    cur.execute(
                        "SELECT 1 FROM information_schema.tables "
                        "WHERE table_schema = 'public' AND table_name = 'tool_categories'"
                    )
                    has_tc = cur.fetchone() is not None
                if has_users and has_tc:
                    print(
                        f"[inline-data-parity] schema ready after {attempt} attempt(s)",
                        flush=True,
                    )
                    return True
            finally:
                conn.close()
        except Exception as exc:
            print(
                f"[inline-data-parity] wait attempt {attempt} error: {exc}",
                file=sys.stderr,
                flush=True,
            )
        time.sleep(2)
    print(
        f"[inline-data-parity] schema not ready after {timeout}s",
        file=sys.stderr,
        flush=True,
    )
    return False


def ensure_system_user():
    """Make sure the synthetic system user (id='0') exists.

    The system user owns the global content (tools/llm_providers/crew_templates
    with user_id='0'). The first cold boot after a wipe needs this row, or
    every list endpoint returns 401 and the UI shows empty states.
    """
    import psycopg2
    try:
        conn = psycopg2.connect(DB_URL, connect_timeout=5)
        try:
            with conn.cursor() as cur:
                cur.execute("SELECT 1 FROM users WHERE id = '0'")
                if cur.fetchone():
                    print("[inline-data-parity] system user already present", flush=True)
                    return True
                cur.execute(
                    "INSERT INTO users (id, username, display_name, role, is_active) "
                    "VALUES ('0', 'system', 'System (Auto-Seed)', 'admin', TRUE) "
                    "ON CONFLICT (id) DO NOTHING"
                )
                inserted = cur.rowcount
            conn.commit()
            print(
                f"[inline-data-parity] system user ensured (inserted={inserted})",
                flush=True,
            )
            return True
        finally:
            conn.close()
    except Exception as exc:
        print(
            f"[inline-data-parity] ensure_system_user error: {exc}",
            file=sys.stderr,
            flush=True,
        )
        return False


def write_marker():
    """Write a marker file so the cold-boot probe knows we got far enough."""
    try:
        marker_path = "/build/app/.inline_data_parity_done"
        with open(marker_path, "w") as fh:
            fh.write("ok\n")
        print(f"[inline-data-parity] marker written: {marker_path}", flush=True)
    except Exception as exc:
        print(
            f"[inline-data-parity] marker write error: {exc}",
            file=sys.stderr,
            flush=True,
        )


def main() -> int:
    print("[inline-data-parity] starting PHASE 24 race-fix", flush=True)
    # Step 1: run migrations idempotently (safe before uvicorn boots)
    run_all_migrations()
    # Step 2: poll schema until it's ready (30s budget, plenty for cold boot)
    if not wait_for_schema(timeout=30):
        return 1
    # Step 3: ensure the synthetic system user exists
    if not ensure_system_user():
        return 1
    # Step 4: write the marker
    write_marker()
    print("[inline-data-parity] done", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
