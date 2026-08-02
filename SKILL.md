# FILESTRUCTURE: addons/agent/shizoai/SKILL.md
# 🛸 o0rb CrewAI Gateway - Operator Manual (SKILLS.md)

This gateway unifies two interfaces in a single FastAPI container (`crewapi:8000`), enabling seamless CrewAI swarm control as a direct chat model (AnythingLLM) or an asynchronous tool for other AIs (MCPHub).

---

## 🅰️ MODE 1: LLM PROVIDER (For AnythingLLM / Chat UIs)

The CrewAI swarm acts as a standard LLM (e.g., GPT-4).

### ⚙️ Client Config (e.g., AnythingLLM)
* **LLM Provider:** Custom OpenAI
* **Base URL:** `http://crewapi:8000/v1`
* **API Key:** `CREWAI_SECRET_KEYGEN24` (from `variables.env`)
* **Chat Model:** Select the crew (e.g., `crewai:finance`). Crews are dynamically fetched via the `/v1/models` endpoint.

### 🧠 Behavior
* **Streaming:** MANDATORY! The client must support text streaming.
* **Heartbeat:** Swarms take minutes. The API sends a heartbeat (`🫀 O0RB SWARM HEARTBEAT`) every 30 seconds to prevent UI timeouts and report token usage.

---

## 🅱️ MODE 2: FAST-MCP SERVER (For MCPHub / Open-WebUI)

Provides the CrewAI swarm as an asynchronous toolset to primary LLMs (e.g., Llama-3, Claude). Uses a ticket/session system to prevent LLM timeouts during long tasks.

### ⚙️ MCPHub Config (`config.yaml`)
Inject this block into your MCPHub configuration:

    mcp_servers:
      - name: "o0rb-crewai"
        type: "sse"
        url: "http://crewapi:8000/mcp/sse"

### 🛠️ MCP Tools (Skills)

**LLM System Prompt Workflow:** *"Use `order` to start a crew. Note the `session_id`. Use `status` every few minutes to check progress and retrieve results."*

#### 1. `help`
* **Function:** Lists available crews (e.g., finance, developer) and active sessions.
* **Usage:** Call first to discover available specialist crews.

#### 2. `order`
* **Function:** Starts a new swarm in the background.
* **Parameters:** * `order_name` (String): Short task title.
  * `context` (String): Detailed swarm instructions.
  * `crew_name` (String): Selected crew to execute the job.
* **Returns:** A `session_id` (Ticket). Returns immediately while the crew works asynchronously.

#### 3. `status`
* **Function:** Checks task progress (CRITICAL TOOL).
* **Parameters:** `session_id` (String).
* **Returns:** State ("Working", "Finished"), runtime, and **Live Thoughts** (~50 recent tokens of agent reasoning). Contains the `FINAL ANSWER` once completed.

#### 4. `stop`
* **Function:** Emergency brake.
* **Parameters:** `session_id` (String).
* **Returns:** Aborts the crew's background thread if it hallucinates or deviates.