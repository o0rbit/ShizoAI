"""
Router Aggregator (Phase 10, 2026-07-06)
========================================
Mounts all entity REST routers + base path `/api`.

Phase 10 design:
- Single `api_router` (APIRouter) with prefix `/api`
- All per-entity routers are sub-routers
- Auth is per-route via `Depends(get_current_user)`
- OpenAPI docs auto-generated from this aggregator

Usage in main.py:
    from app.api.router import api_router
    app.include_router(api_router)
"""
from __future__ import annotations

from fastapi import APIRouter

# Import all entity routers
from app.api.crews import router as crews_router
from app.api.agents import router as agents_router
from app.api.tasks import router as tasks_router
from app.api.tools import router as tools_router
from app.api.knowledge import router as knowledge_router
from app.api.kickoffs import router as kickoffs_router
from app.api.results import router as results_router
from app.api.human_input import router as human_input_router
from app.api.llm_providers import router as llm_providers_router
from app.api.env import router as env_router
from app.api.oauth import router as oauth_router
from app.api.scheduler import router as scheduler_router
from app.api.monitoring import router as monitoring_router
from app.api.templates import router as templates_router
from app.api.users import router as users_router
from app.api.categories import router as categories_router        # Phase 15
from app.api.tool_categories import router as tool_categories_router  # Phase 15
from app.api.mcphub import router as mcphub_router  # MCPHub proxy (Streamlit parity)
from app.api.awesome_templates import router as awesome_templates_router  # 3 Git-Repos templates
from app.api.awesome_tools import router as awesome_tools_router  # AST-based tool scan
from app.api.crewai_tools import router as crewai_tools_router  # 74 default CrewAI tools
from app.api.kanban import router as kanban_router  # Phase 28: full kanban board CRUD

api_router = APIRouter(prefix="/api")

# ── Entities (Phase 10 REST CRUD) ──
api_router.include_router(crews_router)
api_router.include_router(agents_router)
api_router.include_router(tasks_router)
api_router.include_router(tools_router)
api_router.include_router(knowledge_router)

# ── Runtime ──
api_router.include_router(kickoffs_router)
api_router.include_router(results_router)
api_router.include_router(human_input_router)

# ── LLM & Auth ──
api_router.include_router(llm_providers_router)
api_router.include_router(env_router)
api_router.include_router(oauth_router)

# ── Operations ──
api_router.include_router(scheduler_router)
api_router.include_router(monitoring_router)
api_router.include_router(templates_router)
api_router.include_router(users_router)
api_router.include_router(categories_router)        # Phase 15
api_router.include_router(tool_categories_router)  # Phase 15

__all__ = ["api_router"]
api_router.include_router(mcphub_router)

api_router.include_router(awesome_templates_router)
api_router.include_router(awesome_tools_router)
api_router.include_router(crewai_tools_router)
api_router.include_router(kanban_router)  # Phase 28: /api/boards, /api/columns, /api/cards, /api/cards/{id}/move
