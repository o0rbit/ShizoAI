# FILEPATH: addons/agent/shizoai-react/build/api/start_studio.py
"""
o0rb ShizoAI Studio — shizoai container entrypoint (Phase 20).

Order of operations (Phase 20 — 2-port architecture):
  1. Auto-seed (crews, knowledge, templates, scheduler, mcphub, awesome-resources)
  2. Discover Ollama models at OLLAMA_HOST
  3. Spawn TWO long-running processes (supervised by this script):
       a) uvicorn main:app  — FastAPI gateway on port 8080 (INTERNAL via shared_net)
          Handles: /api/* (REST endpoints, BetterAuth, OIDC, monitoring, MCP client)
       b) node /ShizoAI-Studio/webui/server.js — Next.js webui on port 3000 (PUBLIC via Caddy)
          Serves: /, /_next/*, /assets/*
          Reverse-proxy: /api/* → http://127.0.0.1:8080/api/* (Next.js rewrites)

  Both share the SAME image; the shizoapi container runs only the FastMCP SSE
  server (mcp_server_api.py) and does NOT use this script.
"""

import os
import sys
import time
import json
import signal
import subprocess
import logging
import urllib.request
from urllib.error import URLError
import importlib.util
import threading

def fetch_ollama_models():
    ollama_host = os.getenv("OLLAMA_HOST", "http://ollama:11434").rstrip("/")
    url = f"{ollama_host}/api/tags"

    print(f"🔍 Verbinde mit Ollama auf {ollama_host}...")

    for _ in range(5):
        try:
            req = urllib.request.Request(url)
            with urllib.request.urlopen(req, timeout=3) as response:
                data = json.loads(response.read().decode())
                models = [m["name"] for m in data.get("models", [])]

                if models:
                    models_str = ",".join(models)
                    os.environ["OLLAMA_MODELS"] = models_str
                    print("✅ Ollama Modelle gefunden:")
                    print(f"   -> {models_str}")
                    return
        except (URLError, Exception) as e:
            print(f"⏳ Ollama noch nicht bereit ({e}). Versuche es in 3 Sekunden erneut...")
            time.sleep(3)

    fallback = os.getenv("OLLAMA_MODELS", "Fallback-Modell")
    print(f"⚠️ Ollama API nach 15 Sekunden nicht erreichbar. Nutze Fallback: {fallback}")


def run_auto_seed():
    """Führt auto_seed.py und import_crew.py beim Start aus (idempotent)."""
    print("\n" + "="*50)
    print("🚀 Starte Auto-Seed (Datenbank + Crews importieren)...")
    print("="*50 + "\n")

    try:
        # 1. Import auto_seed für Default Crews
        spec = importlib.util.spec_from_file_location("auto_seed", "/ShizoAI-Studio/api/auto_seed.py")
        auto_seed = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(auto_seed)
        auto_seed.main()
        print("✅ auto_seed.py abgeschlossen.\n")
    except Exception as e:
        print(f"⚠️ auto_seed.py Fehler: {e}")

    try:
        # 2. Seed Builtin Templates (Markdown + YAML)
        spec = importlib.util.spec_from_file_location("seed_builtin_templates", "/ShizoAI-Studio/api/seed_builtin_templates.py")
        seed_builtin = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(seed_builtin)
        seed_builtin.main()
        print("✅ seed_builtin_templates.py abgeschlossen.\n")
    except Exception as e:
        print(f"⚠️ seed_builtin_templates.py Fehler: {e}")

    try:
        # 3. Import Crews aus Git-Repos
        spec = importlib.util.spec_from_file_location("import_crew", "/ShizoAI-Studio/api/import_crew.py")
        import_crew = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(import_crew)
        import_crew.main()
        print("✅ import_crew.py abgeschlossen.\n")
    except Exception as e:
        print(f"⚠️ import_crew.py Fehler: {e}")

    try:
        # 3b. Import knowledge sources from assets/knowledge/*.md (idempotent sync)
        spec = importlib.util.spec_from_file_location("import_knowledge", "/ShizoAI-Studio/api/import_knowledge.py")
        import_knowledge = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(import_knowledge)
        import_knowledge.main()
        print("✅ import_knowledge.py abgeschlossen.\n")
    except Exception as e:
        print(f"⚠️ import_knowledge.py Fehler: {e}")

    try:
        # 3c. Sync awesome-templates (crewAI v2 YAML repos cloned at build time)
        # Bug #221-AWESOME-AUTOSEED: previously this only happened via manual
        # POST /api/awesome-templates/sync, so the 23 awesome crews were lost
        # on every container restart (wiped DB or fresh image). Now we call
        # the underlying _scan_repo logic directly (the async endpoint
        # wrapper requires Depends() context we don't have at startup).
        from app.api.awesome_templates import (
            AWESOME_BASE, AWESOME_REPOS, _db_conn, _scan_repo,
        )
        with _db_conn() as _conn:
            imported_total = skipped_total = 0
            for _repo in AWESOME_REPOS:
                _repo_dir = AWESOME_BASE / _repo / "crews"
                if not _repo_dir.is_dir():
                    _repo_dir = AWESOME_BASE / _repo
                if not _repo_dir.is_dir():
                    continue
                _imp, _skp = _scan_repo(_conn, _repo_dir, f"Awesome — {_repo}")
                imported_total += _imp
                skipped_total += _skp
            _conn.commit()
        print(f"✅ awesome-templates auto-sync: {imported_total} imported\\n")
    except Exception as e:
        print(f"⚠️ awesome-templates auto-sync Fehler: {e}")

    try:
        # 4. Scheduler initialisieren — aktive Schedules aus DB laden
        spec = importlib.util.spec_from_file_location("scheduler", "/ShizoAI-Studio/api/app/scheduler/scheduler.py")
        scheduler = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(scheduler)
        n = scheduler.init_from_db()
        print(f"⏰ Scheduler initialisiert: {n} aktive Schedules geladen\n")
    except Exception as e:
        print(f"⚠️ Scheduler Init Fehler: {e}")

    print("="*50)
    print("✨ Auto-Seed abgeschlossen!")
    print("="*50 + "\n")


def run_all_seeders():
    """Seed asynchronously after FastAPI had time to migrate the database."""
    time.sleep(5)
    run_auto_seed()
    logger = logging.getLogger("start_studio")
    # Run our new comprehensive seed runner (1:1 port of shizoai-streamlit)
    try:
        spec = importlib.util.spec_from_file_location(
            "auto_seed_runner", "/ShizoAI-Studio/api/auto_seed_runner.py"
        )
        as_mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(as_mod)
        as_mod.run_all_seeds()
        logger.info("auto_seed_runner completed")
    except Exception as exc:
        logger.warning("auto_seed_runner skipped: %s", exc)
    for module_name, filename, function_name in (
        ("seed_tools_from_repos", "seed_tools_from_repos.py", "seed_awesome_repo_tools"),
        ("mcphub_client", "mcphub_client.py", "run_startup_import"),
    ):
        try:
            spec = importlib.util.spec_from_file_location(module_name, f"/ShizoAI-Studio/api/{filename}")
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            result = getattr(module, function_name)()
            logger.info("%s completed: %s", module_name, result)
        except Exception as exc:
            logger.warning("%s skipped: %s", module_name, exc)


def spawn_long_running():
    """
    Spawn the two long-running services as supervised subprocesses:
      1. uvicorn main:app   (port 8080, FastAPI gateway, INTERNAL)
      2. next start         (port 3000, Next.js webui,     PUBLIC)

    Both share the same container. If either dies, kill the other and exit
    non-zero so the container restarts (matches Phase 20 health contract).
    """
    webui_dir = "/ShizoAI-Studio/webui"
    webui_entry = os.path.join(webui_dir, "server.js")

    if not os.path.exists(webui_entry):
        print(f"❌ Next.js standalone entrypoint missing: {webui_entry}")
        print("   Did the Dockerfile Stage 0 / 4 run successfully?")
        sys.exit(1)

    # ── Process 1: FastAPI gateway (uvicorn, port 8080) ──
    fastapi_cmd = [
        sys.executable, "-m", "uvicorn", "main:app",
        "--host", "0.0.0.0",
        "--port", "8080",
        "--app-dir", "/ShizoAI-Studio/api",
        "--proxy-headers",
        "--forwarded-allow-ips", "*",
        "--log-level", "info",
    ]
    print(f"🚀 Starting FastAPI gateway (uvicorn) on :8080 — INTERNAL")
    fastapi_proc = subprocess.Popen(
        fastapi_cmd,
        cwd="/ShizoAI-Studio/api",
        stdout=sys.stdout,
        stderr=subprocess.STDOUT,
    )

    # ── Process 2: Next.js standalone webui (port 3000) ──
    # Next.js standalone accepts: PORT=3000 node server.js
    # or: node server.js -p 3000. We use the env var to keep it terse.
    webui_env = os.environ.copy()
    webui_env["PORT"] = "3000"
    webui_env["HOSTNAME"] = "0.0.0.0"
    webui_env["NEXT_INTERNAL_API_URL"] = "http://127.0.0.1:8080"

    webui_cmd = ["node", webui_entry]
    print(f"🌐 Starting Next.js webui (standalone) on :3000 — PUBLIC")
    webui_proc = subprocess.Popen(
        webui_cmd,
        cwd=webui_dir,
        env=webui_env,
        stdout=sys.stdout,
        stderr=subprocess.STDOUT,
    )

    # Fast-start means serve first and import in the background, not skip import.
    # Bug #128 fix: daemon=False so the seed thread is NOT killed on SIGTERM
    # before it finishes (daemon threads get killed abruptly at interpreter shutdown).
    # The thread tracks itself in a global so the supervisor can wait on shutdown.
    threading.Thread(target=run_all_seeders, name="shizoai-auto-import", daemon=False).start()

    # ── Signal forwarding: SIGTERM/SIGINT → both children, then exit ──
    def _shutdown(signum, frame):
        print(f"\n⚠️ Received signal {signum}; shutting down children...")
        for p in (fastapi_proc, webui_proc):
            if p.poll() is None:
                try:
                    p.terminate()
                except Exception:
                    pass
        # Give them 5s to exit cleanly
        for p in (fastapi_proc, webui_proc):
            try:
                p.wait(timeout=5)
            except subprocess.TimeoutExpired:
                p.kill()
        sys.exit(0)

    signal.signal(signal.SIGTERM, _shutdown)
    signal.signal(signal.SIGINT, _shutdown)

    # ── Supervisor loop: if either child dies, kill the other and exit ──
    print("=" * 60)
    print("✅ shizoai ready:")
    print("   • FastAPI gateway  →  http://0.0.0.0:8080 (internal)")
    print("   • Next.js webui    →  http://0.0.0.0:3000 (public via Caddy)")
    print("=" * 60)

    while True:
        time.sleep(2)
        f_alive = fastapi_proc.poll() is None
        w_alive = webui_proc.poll() is None
        if not f_alive and not w_alive:
            print("❌ Both children exited; nothing to supervise. Stopping.")
            sys.exit(0)
        if not f_alive:
            print(f"❌ FastAPI gateway exited rc={fastapi_proc.returncode}; killing webui")
            try: webui_proc.kill()
            except Exception: pass
            sys.exit(1)
        if not w_alive:
            print(f"❌ Next.js webui exited rc={webui_proc.returncode}; killing fastapi")
            try: fastapi_proc.kill()
            except Exception: pass
            sys.exit(1)


if __name__ == "__main__":
    # Cold-boot safety: default to fast service availability.
    # Optional seed/import work can block on external services; do not let it keep
    # /login, /api/auth/login or /api/auth/oidc/start offline.
    if os.getenv("SHIZOAI_FAST_START", "1") != "0":
        # Bug #128 fix: do NOT sys.exit(0) here — that would kill the daemon
        # thread that runs run_all_seeders(). The supervisor loop below keeps
        # both child processes alive; the daemon seed thread completes its
        # work asynchronously while uvicorn is already serving traffic.
        fetch_ollama_models()
        spawn_long_running()
        # Fall through to the supervisor loop (do NOT sys.exit(0)).

    # 1. Auto-Seed ausführen (idempotent)
    run_auto_seed()

    # 1b. Seed awesome-resources tools (idempotent)
    try:
        logger = logging.getLogger("start_studio")
        spec = importlib.util.spec_from_file_location("seed_tools_from_repos", "/ShizoAI-Studio/api/seed_tools_from_repos.py")
        seed_tools = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(seed_tools)
        new_count = seed_tools.seed_awesome_repo_tools()
        logger.info(f"✅ Awesome CrewAI Tools seed: {new_count} new tools registered")
    except Exception as e:
        logger = logging.getLogger("start_studio")
        logger.warning(f"⚠️ seed_tools_from_repos skipped: {e}")

    # 1c. Import MCPHub servers/tools (one-shot, idempotent; skip if unavailable)
    try:
        spec = importlib.util.spec_from_file_location("mcphub_client", "/ShizoAI-Studio/api/mcphub_client.py")
        mcphub = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mcphub)
        mcphub.run_startup_import()
        logger.info("✅ MCPHub server import completed")
    except Exception as e:
        logger = logging.getLogger("start_studio")
        logger.warning(f"⚠️ MCPHub import skipped: {e}")

    # 2. Ollama Modelle abfragen
    fetch_ollama_models()

    # 3. Beide Prozesse (FastAPI 8080 + Next.js 3000) supervised starten.
    # IMPORTANT: this must not be delayed by optional seed/import work.
    # Login/OIDC must be available immediately after container restart.
    spawn_long_running()
