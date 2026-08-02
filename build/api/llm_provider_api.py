"""
LLM Provider API — OpenAI Emulation für AnythingLLM und andere Clients
=======================================================================
Exponiert /v1/models und /v1/chat/completions als OpenAI-kompatible Endpoints.
Kommuniziert mit ShizoAI Agents intern.
"""
import logging
import asyncio
import json
import time
from datetime import datetime
from fastapi import APIRouter, Request, Depends, HTTPException, Header
from fastapi.responses import StreamingResponse
from sqlalchemy import text

# ── Structured Logging Setup ──
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)
logger = logging.getLogger("llm_provider")

# ── Interne Imports ──
import importlib.util
spec = importlib.util.spec_from_file_location(
    "session_manager",
    "/ShizoAI-Studio/api/session_manager.py"
)
sm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sm)
engine = sm.engine

# ── API Key Dependency ──
# Rebrand note: /ShizoAI-Studio/api is put directly on sys.path by the gateway;
# it is not necessarily importable as a Python package named `api`.
# Keep this module free of core_imports imports; core_imports imports this file
# to mount `router`, so importing it back causes a circular DEGRADED state.

def verify_api_key_header(
    x_api_key: str = Header(default=None, alias="x-api-key"),
    authorization: str = Header(default=None, alias="Authorization"),
):
    """FastAPI Dependency: Prüfe API Key oder raise 401."""
    candidate = x_api_key
    if not candidate and authorization:
        prefix = "Bearer "
        candidate = authorization[len(prefix):].strip() if authorization.startswith(prefix) else authorization.strip()
    if not sm.verify_api_key(candidate):
        raise HTTPException(
            status_code=401,
            detail="Invalid or missing API key",
            headers={"WWW-Authenticate": "ApiKey"}
        )
    return candidate


# ── Router erstellen ──
router = APIRouter(prefix="/v1", tags=["OpenAI Emulation"])


# =========================================================================================
# 1. MODEL DISCOVERY
# =========================================================================================
@router.get("/models", dependencies=[Depends(verify_api_key_header)])
async def list_models():
    """
    Listet verfügbare Crews als OpenAI-Modelle.
    AnythingLLM nutzt diesen Endpoint für das Model-Dropdown.
    """
    logger.debug("📋 /v1/models listing requested")
    models_list = []

    try:
        with engine.connect() as connection:
            result = connection.execute(text("SELECT name FROM crews WHERE is_active = true;"))
            for row in result:
                crew_name = row[0]
                models_list.append({
                    "id": f"shizoai:{crew_name.lower().replace(' ', '-')}",
                    "object": "model",
                    "created": int(time.time()),
                    "owned_by": "o0rb"
                })
    except Exception as e:
        logger.warning(f"⚠️ DB-Fehler beim Laden der Modelle: {e}")
        # Fallback falls DB leer oder Tabelle noch nicht existiert
        models_list = [
            {"id": "shizoai:default", "object": "model", "created": int(time.time()), "owned_by": "o0rb"}
        ]

    return {"object": "list", "data": models_list}


# =========================================================================================
# 2. CHAT COMPLETION (Streaming)
# =========================================================================================
async def run_crew_and_stream(user_prompt: str, model_name: str):
    """
    Startet die Crew synchron im Hintergrund und streamt asynchron.
    Implementiert Heartbeat alle 30s um UI-Timeout zu verhindern.
    """
    loop = asyncio.get_running_loop()
    queue = asyncio.Queue()

    start_time = datetime.now()
    short_prompt = " ".join(user_prompt.split()[:5]) + "..."
    crew_status = {"status": "Booting up...", "tokens": 0}

    # ── Callback für Crew-Events ──
    def agent_step_callback(step_output):
        crew_status["status"] = "Full on the Job 🚀"
        crew_status["tokens"] += 125
        msg = f"⏳ **Agent ({model_name}) handelt:** {str(step_output)[:100]}...\n\n"
        loop.call_soon_threadsafe(queue.put_nowait, msg)

    def run_crew_sync():
        """Hintergrund-Task: Crew laden und ausführen."""
        time.sleep(1)  # Buffer für UI
        actual_crew_name = model_name.replace("shizoai:", "").strip().replace("-", " ")
        loop.call_soon_threadsafe(queue.put_nowait, f"⚙️ **Konstruiere Crew '{actual_crew_name}'...**\n\n")

        try:
            # Import bridge
            try:
                from shizoai_bridge import create_research_agent, create_trading_agent
                bridge_loaded = True
            except ImportError:
                bridge_loaded = False

            if bridge_loaded:
                agents = [create_research_agent(None), create_trading_agent(None)]
                for a in agents:
                    a.step_callback = agent_step_callback
            else:
                from crewai import Agent
                agents = [Agent(
                    role="Analyst",
                    goal="Analyze",
                    backstory="Expert",
                    step_callback=agent_step_callback
                )]

            from crewai import Task, Crew, Process
            tasks = [Task(description=user_prompt, expected_output="Detailed analysis.", agent=agents[0])]
            crew = Crew(
                agents=agents,
                tasks=tasks,
                process=Process.hierarchical,
                manager_llm="ollama/mistral-nemo:12b-instruct-2407-q5_K_M"
            )

            result = crew.kickoff()
            return str(result)

        except Exception as e:
            logger.error(f"❌ Crew Execution Fehler: {e}")
            return f"Fehler: {str(e)}"

    # ── Stream: Init ──
    yield f"data: {json.dumps({'choices': [{'delta': {'content': f'📡 Verbinde mit **{model_name}**...\n\n'}}]})}\n\n"

    # ── Background Task starten ──
    crew_task = asyncio.create_task(asyncio.to_thread(run_crew_sync))
    last_heartbeat = start_time

    # ── Heartbeat Loop ──
    while not crew_task.done() or not queue.empty():
        try:
            msg = await asyncio.wait_for(queue.get(), timeout=1.0)
            yield f"data: {json.dumps({'choices': [{'delta': {'content': msg}}]})}\n\n"
        except asyncio.TimeoutError:
            current_time = datetime.now()
            elapsed = (current_time - last_heartbeat).total_seconds()

            if elapsed >= 30:
                last_heartbeat = current_time
                status = crew_status["status"]

                heartbeat = (
                    f"\n\n---\n"
                    f"🫀 **O0RB SWARM HEARTBEAT**\n"
                    f"- **Task**: `{short_prompt}`\n"
                    f"- **Start**: `{start_time.strftime('%H:%M:%S')}`\n"
                    f"- **Now**: `{current_time.strftime('%H:%M:%S')}`\n"
                    f"- **Tokens**: `~{crew_status['tokens']}`\n"
                    f"- **Crew**: `{model_name}`\n"
                    f"- **Status**: `{status}`\n"
                    f"---\n\n"
                )
                yield f"data: {json.dumps({'choices': [{'delta': {'content': heartbeat}}]})}\n\n"
            continue

    # ── Finales Resultat ──
    final_result = await crew_task
    yield f"data: {json.dumps({'choices': [{'delta': {'content': f'\n\n🎯 **Result:**\n{final_result}'}}]})}\n\n"
    yield "data: [DONE]\n\n"


@router.post("/chat/completions", dependencies=[Depends(verify_api_key_header)])
async def chat_completions(request: Request):
    """
    OpenAI-kompatibler Chat-Endpoint.
    Akzeptiert Streaming und Non-Streaming Requests.
    """
    body = await request.json()
    messages = body.get("messages", [])
    user_prompt = messages[-1]["content"] if messages else ""
    requested_model = body.get("model", "shizoai:default")
    is_stream = body.get("stream", False)

    logger.info(f"💬 Chat Request: model={requested_model}, stream={is_stream}, prompt_len={len(user_prompt)}")

    if is_stream:
        return StreamingResponse(
            run_crew_and_stream(user_prompt, requested_model),
            media_type="text/event-stream"
        )
    else:
        # Non-Streaming: Nur mit API Key erlaubt
        logger.warning("⚠️ Non-Streaming Request (Timeout-Risiko)")
        return {
            "id": "chatcmpl-shizoai",
            "object": "chat.completion",
            "model": requested_model,
            "choices": [{
                "message": {
                    "role": "assistant",
                    "content": "Bitte Streaming im Client aktivieren (estream=true)"
                }
            }]
        }


# =========================================================================================
# 3. LEGACY COMPATIBILITY (Direct ShizoAI Bridge)
# =========================================================================================
@router.get("/completion", dependencies=[Depends(verify_api_key_header)])
async def legacy_completion(prompt: str, model: str = "shizoai:default"):
    """
    Legacy Endpoint für direkte Prompt-Verarbeitung.
    Nutzt das ShizoAI Swarm Pattern.
    """
    logger.info(f"📝 Legacy Completion: model={model}")
    return {"status": "use /v1/chat/completions instead", "model": model}