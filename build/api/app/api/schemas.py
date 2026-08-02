"""
Pydantic Schemas for ShizoAI REST API (Phase 10, 2026-07-06)
============================================================
Single source of truth for request/response shapes. Used by:
- FastAPI routers (request validation + response serialization)
- OpenAPI docs (auto-generated from these)
- React UI (TypeScript types can be generated from these later)

Design choices:
- All schemas are Pydantic v2 (BaseModel)
- `model_config = ConfigDict(from_attributes=True)` for SQLAlchemy compat
- IDs are int (DB primary keys)
- JSON columns (agent_ids, tool_ids, ...) are `list[str|int]`
- Optional fields use `Optional[T] = None` (not required)
- Datetime fields use `str` (ISO 8601) for clean JSON serialization
"""
from __future__ import annotations

from datetime import datetime
from typing import Any, Optional, Union
from pydantic import BaseModel, ConfigDict, Field


class _Base(BaseModel):
    """Base schema — all others inherit this."""
    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        use_enum_values=True,
        str_strip_whitespace=True,
    )


# ═══════════════════════════════════════════════════════════════════════
# COMMON
# ═══════════════════════════════════════════════════════════════════════
class PaginationParams(_Base):
    """Pagination query params."""
    limit: int = Field(default=50, ge=1, le=500)
    offset: int = Field(default=0, ge=0)


class MessageResponse(_Base):
    """Generic message response."""
    message: str
    detail: Optional[str] = None


class CountResponse(_Base):
    """Count response."""
    count: int


# ═══════════════════════════════════════════════════════════════════════
# CREW
# ═══════════════════════════════════════════════════════════════════════
class CrewBase(_Base):
    name: str = Field(..., min_length=1, max_length=200)
    goal: Optional[str] = None
    process: str = Field(default="sequential", pattern="^(sequential|hierarchical)$")
    max_rpm: int = Field(default=1000, ge=1, le=10000)
    planning: bool = False
    manager_llm: Optional[str] = None
    agent_ids: list[int] = Field(default_factory=list)
    task_ids: list[int] = Field(default_factory=list)
    knowledge_source_ids: list[int] = Field(default_factory=list)
    category_id: Optional[int] = None
    status: Optional[str] = Field(default="backlog", pattern="^(backlog|todo|in_progress|review|done)$")
    is_active: bool = True


class CrewCreate(CrewBase):
    pass


class CrewUpdate(_Base):
    name: Optional[str] = Field(None, min_length=1, max_length=200)
    goal: Optional[str] = None
    process: Optional[str] = Field(None, pattern="^(sequential|hierarchical)$")
    max_rpm: Optional[int] = Field(None, ge=1, le=10000)
    planning: Optional[bool] = None
    manager_llm: Optional[str] = None
    agent_ids: Optional[list[int]] = None
    task_ids: Optional[list[int]] = None
    knowledge_source_ids: Optional[list[int]] = None
    category_id: Optional[int] = None
    status: Optional[str] = Field(None, pattern="^(backlog|todo|in_progress|review|done)$")
    is_active: Optional[bool] = None


class Crew(CrewBase):
    id: int
    user_id: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


# ═══════════════════════════════════════════════════════════════════════
# AGENT
# ═══════════════════════════════════════════════════════════════════════
class AgentBase(_Base):
    name: str = Field(..., min_length=1, max_length=200)
    role: Optional[str] = None
    goal: Optional[str] = None
    backstory: Optional[str] = None
    tool_ids: list[str] = Field(default_factory=list)
    knowledge_source_ids: list[int] = Field(default_factory=list)
    llm_model: Optional[str] = None
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    max_iter: int = Field(default=25, ge=1, le=200)
    allow_delegation: bool = True
    verbose: bool = False
    cache: bool = True
    category_id: Optional[int] = None
    status: Optional[str] = Field(default="backlog", pattern="^(backlog|todo|in_progress|review|done)$")
    is_active: bool = True


class AgentCreate(AgentBase):
    crew_id: Optional[int] = None


class AgentUpdate(_Base):
    name: Optional[str] = Field(None, min_length=1, max_length=200)
    role: Optional[str] = None
    goal: Optional[str] = None
    backstory: Optional[str] = None
    tool_ids: Optional[list[str]] = None
    knowledge_source_ids: Optional[list[int]] = None
    llm_model: Optional[str] = None
    temperature: Optional[float] = Field(None, ge=0.0, le=2.0)
    max_iter: Optional[int] = Field(None, ge=1, le=200)
    allow_delegation: Optional[bool] = None
    verbose: Optional[bool] = None
    status: Optional[str] = Field(None, pattern="^(backlog|todo|in_progress|review|done)$")
    cache: Optional[bool] = None
    category_id: Optional[int] = None
    is_active: Optional[bool] = None


class Agent(AgentBase):
    id: int
    crew_id: Optional[int] = None
    user_id: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


# ═══════════════════════════════════════════════════════════════════════
# TASK
# ═══════════════════════════════════════════════════════════════════════
class TaskBase(_Base):
    name: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = None
    expected_output: Optional[str] = None
    agent_id: Optional[int] = None
    context_from_async_tasks_ids: list[int] = Field(default_factory=list)
    context_from_sync_tasks_ids: list[int] = Field(default_factory=list)
    async_execution: bool = False
    category_id: Optional[int] = None
    status: Optional[str] = Field(default="backlog", pattern="^(backlog|todo|in_progress|review|done)$")


class TaskCreate(TaskBase):
    crew_id: Optional[int] = None


class TaskUpdate(_Base):
    name: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = None
    expected_output: Optional[str] = None
    agent_id: Optional[int] = None
    context_from_async_tasks_ids: Optional[list[int]] = None
    context_from_sync_tasks_ids: Optional[list[int]] = None
    async_execution: Optional[bool] = None
    category_id: Optional[int] = None
    status: Optional[str] = Field(None, pattern="^(backlog|todo|in_progress|review|done)$")
    is_completed: Optional[bool] = None


class Task(TaskBase):
    id: int
    crew_id: Optional[int] = None
    is_completed: bool = False
    user_id: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


# ═══════════════════════════════════════════════════════════════════════
# TOOL
# ═══════════════════════════════════════════════════════════════════════
class ToolBase(_Base):
    name: str = Field(..., min_length=1, max_length=200)
    description: str = ""
    parameters: dict[str, Any] = Field(default_factory=dict)
    category: Optional[str] = None
    code: Optional[str] = None
    is_active: bool = True


class ToolCreate(ToolBase):
    pass


class ToolUpdate(_Base):
    name: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = None
    parameters: Optional[dict[str, Any]] = None
    category: Optional[str] = None
    code: Optional[str] = None
    is_active: Optional[bool] = None


class Tool(ToolBase):
    id: str  # tool_xxx (string ID from JSON entities)
    user_id: Optional[str] = None


# ═══════════════════════════════════════════════════════════════════════
# KNOWLEDGE
# ═══════════════════════════════════════════════════════════════════════
class KnowledgeBase(_Base):
    name: str = Field(..., min_length=1, max_length=200)
    description: str = ""
    content: Optional[str] = None
    source_type: Optional[str] = None  # text, url, file, pdf, etc.
    source_path: Optional[str] = None
    metadata: dict[str, Any] = Field(default_factory=dict)
    chunk_size: int = Field(default=1000, ge=100, le=10000)
    chunk_overlap: int = Field(default=200, ge=0, le=2000)
    # Bug #221-KNOWLEDGE-FILTER (2026-07-23): top-level convenience fields so
    # the React filter can match without re-parsing metadata.
    collection: Optional[str] = None  # extracted from metadata->>'collection'
    subfolder: Optional[str] = None   # extracted from metadata->>'subfolder' 


class KnowledgeCreate(KnowledgeBase):
    pass


class KnowledgeUpdate(_Base):
    name: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = None
    content: Optional[str] = None
    source_type: Optional[str] = None
    source_path: Optional[str] = None
    metadata: Optional[dict[str, Any]] = None
    chunk_size: Optional[int] = Field(None, ge=100, le=10000)
    chunk_overlap: Optional[int] = Field(None, ge=0, le=2000)


class Knowledge(KnowledgeBase):
    id: int
    user_id: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    category_id: Optional[int] = None  # FK -> knowledge_categories.id (populated by GET /api/knowledge/categories)
    category_name: Optional[str] = None  # convenience join name (populated by GET /api/knowledge)


# ═══════════════════════════════════════════════════════════════════════
# KICKOFF
# ═══════════════════════════════════════════════════════════════════════
class KickoffCreate(_Base):
    crew_id: int
    inputs: dict[str, Any] = Field(default_factory=dict)
    metadata: dict[str, Any] = Field(default_factory=dict)


class Kickoff(_Base):
    id: int
    # Bug #89: kickoff_history.crew_id is nullable (FK ON DELETE SET NULL).
    # Older kickoffs that survive crew deletion have crew_id IS NULL.
    crew_id: Optional[int] = None
    crew_name: Optional[str] = None
    user_id: Optional[str] = None
    inputs: dict[str, Any] = Field(default_factory=dict)
    status: str  # pending | running | paused | completed | failed | stopped
    started_at: Optional[str] = None
    finished_at: Optional[str] = None
    duration_seconds: Optional[float] = None
    error: Optional[str] = None
    output_summary: Optional[str] = None
    parent_kickoff_id: Optional[int] = None
    metadata: dict[str, Any] = Field(default_factory=dict)
    created_at: Optional[str] = None


# ═══════════════════════════════════════════════════════════════════════
# HUMAN INPUT
# ═══════════════════════════════════════════════════════════════════════
class HumanInputCreate(_Base):
    kickoff_id: int
    question: str
    task_id: Optional[int] = None


class HumanInputAnswer(_Base):
    answer: str


class HumanInput(_Base):
    id: int
    kickoff_id: int
    task_id: Optional[int] = None
    question: str
    answer: Optional[str] = None
    status: str  # pending | answered
    created_at: Optional[str] = None
    answered_at: Optional[str] = None


# ═══════════════════════════════════════════════════════════════════════
# RESULT
# ═══════════════════════════════════════════════════════════════════════
class Result(_Base):
    id: int
    crew_id: Optional[int] = None
    kickoff_id: Optional[int] = None
    crew_name: Optional[str] = None
    inputs: dict[str, Any] = Field(default_factory=dict)
    result: Optional[str] = None
    user_id: Optional[str] = None
    metadata: dict[str, Any] = Field(default_factory=dict)
    created_at: Optional[str] = None
    # Bug fix (2026-07-30): the frontend's results table renders STARTED +
    # DURATION columns. session_manager.get_results() LEFT JOINs
    # kickoff_history and populates status/started_at/finished_at/
    # duration_seconds, but the response_model=list[Result] schema stripped
    # them so the response was missing them and the UI displayed empty.
    status: Optional[str] = None
    kickoff_status: Optional[str] = None
    started_at: Optional[str] = None
    finished_at: Optional[str] = None
    duration_seconds: Optional[float] = None


# ═══════════════════════════════════════════════════════════════════════
# LLM PROVIDER
# ═══════════════════════════════════════════════════════════════════════
class LLMProviderBase(_Base):
    name: str = Field(..., min_length=1, max_length=200)
    provider_type: str = Field(..., pattern="^(openai|anthropic|ollama|groq|azure|cohere|google|mistral|openrouter|custom)$")
    api_base: Optional[str] = None
    api_key_ref: Optional[str] = None  # Reference to env_vars entry
    model: Optional[str] = None
    available_models: list[str] = Field(default_factory=list)
    parameters: dict[str, Any] = Field(default_factory=dict)
    is_active: bool = True
    is_default: bool = False


class LLMProviderCreate(LLMProviderBase):
    api_key: Optional[str] = None  # Plaintext on create; encrypted before storage


class LLMProviderUpdate(_Base):
    name: Optional[str] = None
    api_base: Optional[str] = None
    api_key: Optional[str] = None
    model: Optional[str] = None
    available_models: Optional[list[str]] = None
    parameters: Optional[dict[str, Any]] = None
    is_active: Optional[bool] = None
    is_default: Optional[bool] = None


class LLMProvider(LLMProviderBase):
    id: int
    user_id: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


class LLMProviderTest(_Base):
    """Result of testing an LLM provider connection."""
    ok: bool
    latency_ms: Optional[float] = None
    error: Optional[str] = None
    models_available: Optional[list[str]] = None


# ═══════════════════════════════════════════════════════════════════════
# ENV VAR
# ═══════════════════════════════════════════════════════════════════════
class EnvVar(_Base):
    name: str = Field(..., min_length=1, max_length=200)
    value: str  # Plaintext on read (after decryption); never returned on list
    description: Optional[str] = None
    is_secret: bool = True
    scope: str = Field(default="global", pattern="^(global|user|crew)$")


class EnvVarCreate(_Base):
    name: str = Field(..., min_length=1, max_length=200)
    value: str
    description: Optional[str] = None
    is_secret: bool = True
    scope: str = "global"


class EnvVarUpdate(_Base):
    value: Optional[str] = None
    description: Optional[str] = None
    is_secret: Optional[bool] = None


class EnvVarRead(_Base):
    """Public view of env var (no value)."""
    name: str
    description: Optional[str] = None
    is_secret: bool
    scope: str
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


# ═══════════════════════════════════════════════════════════════════════
# SCHEDULE
# ═══════════════════════════════════════════════════════════════════════
class ScheduleBase(_Base):
    name: str = Field(..., min_length=1, max_length=200)
    crew_id: int
    cron_expression: str = Field(..., pattern=r'^[\*\d\-,/]+\s+[\*\d\-,/]+\s+[\*\d\-,/]+\s+[\*\d\-,/]+\s+[\*\d\-,/]+$')
    inputs: dict[str, Any] = Field(default_factory=dict)
    is_enabled: bool = True


class ScheduleCreate(ScheduleBase):
    pass


class ScheduleUpdate(_Base):
    name: Optional[str] = None
    cron_expression: Optional[str] = None
    inputs: Optional[dict[str, Any]] = None
    is_enabled: Optional[bool] = None


class Schedule(ScheduleBase):
    id: int
    user_id: Optional[str] = None
    last_run_at: Optional[str] = None
    next_run_at: Optional[str] = None
    run_count: int = 0
    created_at: Optional[str] = None


# ═══════════════════════════════════════════════════════════════════════
# MONITORING
# ═══════════════════════════════════════════════════════════════════════
class LLMUsageEvent(_Base):
    id: int
    kickoff_id: Optional[int] = None
    task_run_id: Optional[int] = None
    provider: str
    model: str
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    cost_usd: Optional[float] = None
    latency_ms: Optional[float] = None
    is_estimated: bool = False
    created_at: Optional[str] = None


class UsageSummary(_Base):
    """Aggregate usage over a time window."""
    period_start: str
    period_end: str
    total_prompt_tokens: int = 0
    total_completion_tokens: int = 0
    total_tokens: int = 0
    total_cost_usd: float = 0.0
    by_provider: dict[str, dict[str, Any]] = Field(default_factory=dict)
    by_model: dict[str, dict[str, Any]] = Field(default_factory=dict)
    kickoff_count: int = 0

# ═══════════════════════════════════════════════════════════════════════
# USERS (Phase 11)
# ═══════════════════════════════════════════════════════════════════════
class User(_Base):
    id: str
    username: str
    email: Optional[str] = None
    is_admin: bool = False
    is_active: bool = True
    created_at: Optional[str] = None
    last_login_at: Optional[str] = None


class UserCreate(_Base):
    username: str = Field(..., min_length=3, max_length=64)
    password: str = Field(..., min_length=8, max_length=128)
    email: Optional[str] = Field(default=None, max_length=255)
    is_admin: bool = False


class UserUpdate(_Base):
    username: Optional[str] = Field(default=None, min_length=3, max_length=64)
    email: Optional[str] = Field(default=None, max_length=255)
    password: Optional[str] = Field(default=None, min_length=8, max_length=128)
    is_admin: Optional[bool] = None
    is_active: Optional[bool] = None


# ═══════════════════════════════════════════════════════════════════════
# CREW TEMPLATES (Phase 11)
# ═══════════════════════════════════════════════════════════════════════
class CrewTemplate(_Base):
    id: str
    name: str
    description: Optional[str] = None
    crew_data: dict[str, Any] = Field(default_factory=dict)
    source_crew_id: Optional[int] = None
    category_id: Optional[str] = None
    is_builtin: bool = False
    is_active: bool = True
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    last_used_at: Optional[str] = None
    # Bug #218-preview: optional rendered YAML so UI preview modal has content
    yaml: Optional[str] = None
    crew_yaml: Optional[str] = None


class CrewTemplateCreate(_Base):
    name: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = Field(default=None, max_length=1000)
    crew_data: dict[str, Any] = Field(default_factory=dict)
    source_crew_id: Optional[int] = None
    category_id: Optional[str] = None


class CrewTemplateUpdate(_Base):
    name: Optional[str] = Field(default=None, min_length=1, max_length=200)
    description: Optional[str] = Field(default=None, max_length=1000)
    crew_data: Optional[dict[str, Any]] = None
    category_id: Optional[str] = None
    is_active: Optional[bool] = None


# ═══════════════════════════════════════════════════════════════════════
# HUMAN-IN-THE-LOOP (Phase 11)
# ═══════════════════════════════════════════════════════════════════════
class HumanInput(_Base):
    id: int
    kickoff_id: int
    task_id: Optional[int] = None
    question: str
    status: str
    answer: Optional[str] = None
    created_at: Optional[str] = None
    answered_at: Optional[str] = None


class HumanInputAnswer(_Base):
    answer: str = Field(..., min_length=1, max_length=8000)


# ═══════════════════════════════════════════════════════════════════════
# KANBAN (Phase 28, 2026-07-20)
# ═══════════════════════════════════════════════════════════════════════
# Read-models for the persisted kanban domain (boards/columns/cards).
# Mirrors the create_*_board/card CRUD functions in app/crud/entities.py.

class KanbanBoard(_Base):
    id: int
    title: str
    description: Optional[str] = None
    user_id: Optional[str] = None
    is_default: bool = False
    color: str = "#3b82f6"
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


class KanbanColumn(_Base):
    id: int
    board_id: int
    title: str
    color: str = "#6b7280"
    position: int = 0
    wip_limit: Optional[int] = None
    created_at: Optional[str] = None
    cards: list["KanbanCard"] = Field(default_factory=list)


class KanbanCard(_Base):
    id: int
    board_id: int
    column_id: int
    title: str
    description: Optional[str] = None
    assignee: Optional[str] = None
    assignee_id: Optional[str] = None
    due_date: Optional[str] = None
    priority: str = "medium"
    color: Optional[str] = None
    position: int = 0
    tags: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


class KanbanBoardFull(KanbanBoard):
    columns: list[KanbanColumn] = Field(default_factory=list)


# ── Create / Update payloads ──
class KanbanBoardCreate(_Base):
    title: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = Field(default=None, max_length=2000)
    is_default: bool = False
    color: str = "#3b82f6"


class KanbanBoardUpdate(_Base):
    title: Optional[str] = Field(default=None, min_length=1, max_length=200)
    description: Optional[str] = Field(default=None, max_length=2000)
    color: Optional[str] = None
    is_default: Optional[bool] = None


class KanbanColumnCreate(_Base):
    board_id: int = Field(..., ge=1)
    title: str = Field(..., min_length=1, max_length=200)
    color: str = "#6b7280"
    position: Optional[int] = Field(default=None, ge=0)
    wip_limit: Optional[int] = Field(default=None, ge=0)


class KanbanColumnUpdate(_Base):
    title: Optional[str] = Field(default=None, min_length=1, max_length=200)
    color: Optional[str] = None
    position: Optional[int] = Field(default=None, ge=0)
    wip_limit: Optional[int] = Field(default=None, ge=0)


class KanbanCardCreate(_Base):
    board_id: int = Field(..., ge=1)
    column_id: int = Field(..., ge=1)
    title: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = Field(default=None, max_length=8000)
    assignee: Optional[str] = Field(default=None, max_length=200)
    assignee_id: Optional[str] = None
    due_date: Optional[str] = None
    priority: str = "medium"
    color: Optional[str] = None
    position: Optional[int] = Field(default=None, ge=0)
    tags: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


class KanbanCardUpdate(_Base):
    title: Optional[str] = Field(default=None, min_length=1, max_length=200)
    description: Optional[str] = Field(default=None, max_length=8000)
    assignee: Optional[str] = Field(default=None, max_length=200)
    assignee_id: Optional[str] = None
    due_date: Optional[str] = None
    priority: Optional[str] = None
    color: Optional[str] = None
    position: Optional[int] = Field(default=None, ge=0)
    tags: Optional[list[str]] = None
    metadata: Optional[dict[str, Any]] = None


class KanbanCardMove(_Base):
    target_column_id: int = Field(..., ge=1)
    target_position: int = Field(..., ge=0)
