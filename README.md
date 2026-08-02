<p align="center">
  <img src="build/img/shizoai-logo.png" alt="ShizoAI" width="220" />
</p>

<h1 align="center">ShizoAI</h1>

<p align="center">
  <strong>Visual AI Agent Studio + MCP/API Gateway for building, organizing, running, and integrating multi-agent workflows.</strong>
</p>

<p align="center">
  <a href="https://github.com/o0rbit/ShizoAI">GitHub</a>
  ·
  <a href="#features">Features</a>
  ·
  <a href="#architecture">Architecture</a>
  ·
  <a href="#quick-start">Quick Start</a>
  ·
  <a href="#project-layout">Project Layout</a>
</p>

---

## What is ShizoAI?

**ShizoAI** is a refork and heavily extended agent studio based on the original CrewAI Studio idea. It combines a **native React UI** with a FastAPI/MCP gateway in a **single container**, so you can design, categorize, run, monitor, import/export, and expose AI-agent workflows from one system.

ShizoAI focuses on practical local/self-hosted agent orchestration:

- Build **Crews**, **Agents**, **Tasks**, **Tools**, and **Knowledge Sources** visually.
- Organize Templates, Crews, Agents, and Tasks with a shared category system.
- Convert live Crews into reusable Templates and import full Template snapshots back into live entities.
- Run Crews from the UI and inspect results, status, and usage metrics.
- Expose MCP and OpenAI-compatible API endpoints for external tools.
- Connect local and remote LLM providers, including Ollama, OpenAI-compatible APIs, OpenRouter, Groq, Google, DeepSeek, vLLM, Unsloth, and more.
- Production-grade auth: native username+password (bcrypt) **and** OIDC via Authentik.

> ShizoAI keeps upstream `crewai` / `crewai_tools` package imports intact where required, while the user-facing system, UI, gateway, and deployment are branded as **ShizoAI** / **Shizopi**.

### Architecture (post-Phase-7)

```
┌──────────────────────────────────────────────────────────────────┐
│  shizoai container (single, multi-stage build)                   │
│                                                                  │
│   ┌────────────┐    ┌──────────────────────────────────────┐    │
│   │ Next.js UI │ ◄──┤   FastAPI Gateway (uvicorn :8080)     │    │
│   │ (static    │    │   ├─ /api/auth/*    (BetterAuth+OIDC)│    │
│   │  export)   │    │   ├─ /api/v1/*      (REST API)       │    │
│   │            │    │   ├─ /mcp, /sse     (MCP gateway)    │    │
│   │  served as │    │   ├─ /_next/static  (StaticFiles)    │    │
│   │  /         │    │   ├─ /metrics       (Prometheus)     │    │
│   │            │    │   └─ /{anything}    (SPA fallback)    │    │
│   └────────────┘    └──────────────────────────────────────┘    │
└─────────┬────────────────────────────────────┬───────────────────┘
          │                                    │
          ▼                                    ▼
   ┌─────────────────┐                ┌──────────────────┐
   │ shizoai-db      │                │ shizoai-redis    │
   │ (postgres 16)   │                │ (redis 7-alpine) │
   └─────────────────┘                └──────────────────┘
```

**Deployment:** `docker compose up shizoai-db shizoai-redis shizoai` — that's it. The single `shizoai` container serves UI + API on port 8080.

---

## Features

### Visual Agent Studio

- **Native React UI** (Next.js 14, TypeScript, TailwindCSS-style classnames).
- Single-page app with client-side routing and 17 entity pages:
  - Crews, Agents, Tasks, Tools, Knowledge, Templates
  - Results, LLM Providers, Env Vars
  - Scheduler, Kanban, Graph, Monitoring, Kickoff, Import/Export
  - Settings, Users, Login
- Compact UI layout with clean dropdowns, inline actions, and no noisy internal IDs in labels.
- Dark/light theme via system preference.
- Static export (`output: 'export'`) — no Node runtime needed in the container.

### Shared Category System

ShizoAI uses one shared category registry for:

- Templates
- Crews
- Agents
- Tasks

This makes it easy to structure whole workflows by topic, project, customer, environment, or purpose.

### Template Engine

Templates are full workflow snapshots, not just metadata.

A template can preserve:

- Crew definition
- Agents
- Tasks
- Tools
- Knowledge Sources
- Category assignment
- Context and agent/task relationships

ShizoAI supports moving live Crews to Templates and importing Templates back into live editable entities.

### Kanban + Graph Views

- Kanban/status dashboard for workflow visibility.
- Aggregate status metrics for Backlog, To Do, In Progress, Review, and Done.
- Graph visualization for Crew/Agent/Task relationships.
- Category and Crew filters for focused views.

### LLM Provider Management

Provider page for configuring and discovering models across multiple backends.

Supported/provider-aware integrations include:

- Ollama
- Ollama Cloud-style model separation
- OpenAI / OpenAI-compatible APIs
- OpenRouter
- Groq
- Google AI Studio / Gemini
- Vertex-style Gemini routing
- DeepSeek
- vLLM
- Unsloth
- Cursor-compatible APIs
- Custom/local providers through environment configuration

OAuth-oriented provider support is being developed where public provider flows make sense. API-key based providers remain supported.

### MCP + API Gateway

ShizoAI includes a FastAPI gateway, internally called **Shizopi**, exposing:

- Health/readiness endpoints
- MCP routes
- SSE MCP support
- OpenAI-compatible `/v1/models` and `/v1/chat/completions` style endpoints
- CRUD-style endpoints for Crews, Agents, Tasks, Tools, Knowledge, Templates, Results, and Kickoff operations

Default ports:

- `3000` — ShizoAI Streamlit UI
- `8080` — Shizopi API/MCP gateway

### Built-in Seeding and Imports

On startup, ShizoAI can seed/import builtin templates and external CrewAI-style examples from cloned resource repositories.

The Docker image currently pulls selected upstream resource repositories into:

```text
/ShizoAI-Studio/awesome-resources/
```

---

## Architecture

ShizoAI has two runtime trees inside the container:

```text
/ShizoAI-Studio/app/   # Streamlit UI
/ShizoAI-Studio/api/   # FastAPI / MCP / gateway / startup
```

The source overlay is intentionally split:

```text
build/app/           # UI-only source files
build/api/           # API/gateway-only source files
build/shared/        # shared models, DB helpers, provider helpers
build/img/           # static UI assets
build/requirements.txt
```

The Dockerfile overlays these into the cloned upstream project:

```Dockerfile
COPY build/app/ /ShizoAI-Studio/app/
COPY build/api/ /ShizoAI-Studio/api/
COPY build/shared/ /ShizoAI-Studio/app/
COPY build/shared/ /ShizoAI-Studio/api/
COPY build/img/ /ShizoAI-Studio/app/img/
COPY build/img/ /ShizoAI-Studio/api/img/
```

`build/shared/` exists because several modules are genuinely needed by both UI and API, for example:

- entity models: `my_agent.py`, `my_task.py`, `my_crew.py`
- database/session helpers: `db_utils.py`, `session_manager.py`, `category_utils.py`
- provider helpers: `llm_providers.py`, `oauth_*`, `codex_oauth_adapter.py`
- template logic: `template_engine.py`
- translations: `i18n.py` and `i18n/*.json`

---

## Quick Start

### 1. Clone

```bash
git clone https://github.com/o0rbit/ShizoAI.git
cd ShizoAI
```

### 2. Build Docker Image

```bash
docker build -f build/Dockerfile -t shizoai:latest .
```

### 3. Run

A minimal standalone run looks like this:

```bash
docker run --rm -it \
  -p 3000:3000 \
  -p 8080:8080 \
  --name shizoai \
  shizoai:latest
```

Then open:

- UI: <http://localhost:3000>
- API health: <http://localhost:8080/health>

> In production or in the o0rb mesh, ShizoAI is usually run with PostgreSQL and service aliases. Internal container traffic should use Docker aliases, not host ports.

---

## Configuration

Configuration and runtime assets are copied into the image from:

```text
assets/config.toml
assets/config.json
assets/crews/
```

The Dockerfile places them under:

```text
/ShizoAI-Studio/.streamlit/config.toml
/ShizoAI-Studio/workspace/user0/o0rb.code/addons/agent/shizoai/assets/config.json
/ShizoAI-Studio/workspace/user0/o0rb.code/addons/agent/shizoai/assets/config.toml
/ShizoAI-Studio/workspace/user0/o0rb.code/addons/agent/shizoai/assets/crews/
```

Sensitive runtime data such as OAuth tokens should **not** be baked into the image.

---

## Environment Variables

Useful environment variables depend on your deployment, but commonly include provider and service configuration such as:

```bash
OLLAMA_HOST=http://ollama:11434
OLLAMA_MODELS=llama3.1:8b,mistral-nemo:latest
OPENAI_API_KEY=...
OPENROUTER_API_KEY=...
GROQ_API_KEY=...
DEEPSEEK_API_KEY=...
GOOGLE_AISTUDIO_API=...
SHIZOAI_API_KEYS=...
```

For a secure deployment, configure secrets through your orchestrator or secret manager rather than committing them to the repository.

---

## API Endpoints

Common endpoints include:

```text
GET  /health
GET  /ready
GET  /metrics
GET  /mcp/status
GET  /v1/models
POST /v1/chat/completions
```

MCP/CRUD routes are mounted under `/mcp`.

Example health check:

```bash
curl http://localhost:8080/health
```

Example OpenAI-compatible model list:

```bash
curl -H "Authorization: Bearer ${SHIZOAI_API_KEY}" \
  http://localhost:8080/v1/models
```

---

## Project Layout

```text
.
├── assets/                 # Config and builtin crew/template assets
├── build/
│   ├── Dockerfile          # Container build definition
│   ├── requirements.txt    # Python dependencies used by the Docker build
│   ├── app/                # Streamlit/UI-only overlay
│   ├── api/                # FastAPI/MCP/gateway-only overlay
│   ├── shared/             # Shared modules copied into both runtime trees
│   └── img/                # Logos, favicon, screenshots/assets
├── TODO.md                 # Current development notes and open split tasks
└── README.md
```

---

## Development Notes

### Validate Python Sources

```bash
python3 -m py_compile $(find build/app build/api build/shared -name '*.py' -print)
```

### Validate i18n JSON

```bash
python3 - <<'PY'
import json, pathlib
for p in pathlib.Path('build/shared/i18n').glob('*.json'):
    json.load(open(p, encoding='utf-8'))
    print('json_ok', p)
PY
```

### Runtime Smoke Checks

After deployment/restart:

```bash
curl -fsS http://localhost:8080/health
curl -fsS http://localhost:3000/_stcore/health
```

Check logs for:

```text
Traceback
ImportError
ModuleNotFoundError
SyntaxError
```

---

## Status

ShizoAI is under active development.

Recently implemented areas include:

- ShizoAI/Shizopi rebrand
- split `build/app`, `build/api`, `build/shared` overlay layout
- shared category system for Templates, Crews, Agents, and Tasks
- Kanban/category integration
- template snapshot import/export improvements
- LLM provider management and usage metrics work
- OAuth-related provider groundwork
- rebuild-safe static asset handling via `build/img`

See [`TODO.md`](TODO.md) for current implementation notes and remaining validation tasks.

---

## Relationship to CrewAI Studio

ShizoAI is a refork/extension built on top of the original CrewAI Studio concept and still uses the upstream `crewai` ecosystem where appropriate.

The project intentionally keeps upstream Python package names/imports such as:

```python
from crewai import ...
import crewai_tools
```

Those are external dependencies and should not be renamed.

---

## License

License information should follow the repository's license file once finalized. If this repository includes upstream CrewAI Studio code, preserve and respect the applicable upstream license notices.

---

<p align="center">
  <strong>ShizoAI — build, run, organize, and expose multi-agent workflows.</strong>
</p>
