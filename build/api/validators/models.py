"""
Pydantic Models für Request Validation
======================================
Phase 2: Input Validation — Stellt sicher dass alle eingehenden Daten
korrekt validiert werden BEVOR sie die Business Logic erreichen.

Erweiterung für MCP Server: Crew, Agent, Task, Tool, Knowledge, Kickoff, Results
"""
from pydantic import BaseModel, Field, field_validator
from typing import Optional, List, Dict, Any
import re
import uuid

# ── Max Lengths ──
MAX_TASK_LENGTH = 10000
MAX_CREW_NAME_LENGTH = 200
MAX_AGENT_NAME_LENGTH = 200
MAX_TOOL_NAME_LENGTH = 100
MAX_KNOWLEDGE_NAME_LENGTH = 200

# ═══════════════════════════════════════════════════════════════════════════
# CREW MODELS
# ═══════════════════════════════════════════════════════════════════════════

class CrewCreate(BaseModel):
    """Create new crew"""
    name: str = Field(..., min_length=1, max_length=MAX_CREW_NAME_LENGTH)
    goal: Optional[str] = Field(None, max_length=1000)
    process: str = Field("sequential", pattern="^(sequential|hierarchical)$")
    max_rpm: Optional[int] = Field(None, ge=1, le=10000)
    manager_llm: Optional[str] = Field(None)
    planning: Optional[bool] = Field(None)
    agent_ids: Optional[list] = Field(None)
    task_ids: Optional[list] = Field(None)

    @field_validator("name")
    @classmethod
    def name_sanitized(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("name cannot be empty")
        return stripped


class CrewUpdate(BaseModel):
    """Update existing crew"""
    crew_id: int
    name: Optional[str] = Field(None, max_length=MAX_CREW_NAME_LENGTH)
    goal: Optional[str] = Field(None, max_length=1000)
    process: Optional[str] = Field(None, pattern="^(sequential|hierarchical)$")
    max_rpm: Optional[int] = Field(None, ge=1, le=10000)
    manager_llm: Optional[str] = Field(None)
    planning: Optional[bool] = Field(None)
    agent_ids: Optional[list] = Field(None)
    task_ids: Optional[list] = Field(None)


class CrewRemove(BaseModel):
    """Remove crew by ID"""
    crew_id: int


class CrewStatusRequest(BaseModel):
    """Get crew status by ID"""
    crew_id: int


# ═══════════════════════════════════════════════════════════════════════════
# AGENT MODELS
# ═══════════════════════════════════════════════════════════════════════════

class AgentCreate(BaseModel):
    """Create new agent"""
    crew_id: Optional[int] = None
    name: str = Field(..., min_length=1, max_length=MAX_AGENT_NAME_LENGTH)
    role: str = Field(..., min_length=1)
    goal: str = Field(..., min_length=1)
    backstory: str = Field(..., min_length=1)
    tools: Optional[List[str]] = Field(default_factory=list)
    verbose: bool = Field(default=False)
    llm_model: Optional[str] = Field(None, max_length=100)

    @field_validator("tools")
    @classmethod
    def tools_not_none(cls, v: List[str]) -> List[str]:
        return v if v else []


class AgentUpdate(BaseModel):
    """Update existing agent"""
    agent_id: int
    crew_id: Optional[int] = Field(None)
    name: Optional[str] = Field(None, max_length=MAX_AGENT_NAME_LENGTH)
    role: Optional[str] = Field(None)
    goal: Optional[str] = Field(None)
    backstory: Optional[str] = Field(None)
    tools: Optional[List[str]] = Field(default_factory=list)
    verbose: Optional[bool] = Field(None)

    @field_validator("tools")
    @classmethod
    def tools_not_none(cls, v: List[str]) -> List[str]:
        return v if v else []


class AgentRemove(BaseModel):
    """Remove agent by ID"""
    agent_id: int


class AgentStatusRequest(BaseModel):
    """Get agent status by ID"""
    agent_id: int


# ═══════════════════════════════════════════════════════════════════════════
# TASK MODELS
# ═══════════════════════════════════════════════════════════════════════════

class TaskCreate(BaseModel):
    """Create new task"""
    crew_id: int
    name: str = Field(..., min_length=1, max_length=200)
    description: str = Field(..., min_length=1, max_length=10000)
    agent_id: int
    expected_output: str = Field(..., min_length=1, max_length=5000)
    tools: Optional[List[str]] = Field(default_factory=list)
    context: Optional[List[int]] = Field(default_factory=list)

    @field_validator("name")
    @classmethod
    def name_sanitized(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("name cannot be empty")
        return stripped


class TaskUpdate(BaseModel):
    """Update existing task"""
    task_id: int
    name: Optional[str] = Field(None, max_length=255)
    description: Optional[str] = Field(None, max_length=10000)
    agent_id: Optional[int] = Field(None)
    expected_output: Optional[str] = Field(None, max_length=5000)
    tools: Optional[List[str]] = Field(default_factory=list)
    context: Optional[List[int]] = Field(default_factory=list)

    @field_validator("tools")
    @classmethod
    def tools_not_none(cls, v: List[str]) -> List[str]:
        return v if v else []


class TaskRemove(BaseModel):
    """Remove task by ID"""
    task_id: int


class TaskStatusRequest(BaseModel):
    """Get task status by ID"""
    task_id: int


# ═══════════════════════════════════════════════════════════════════════════
# TOOL MODELS
# ═══════════════════════════════════════════════════════════════════════════

class ToolCreate(BaseModel):
    """Create new tool"""
    name: str = Field(..., min_length=1, max_length=MAX_TOOL_NAME_LENGTH)
    description: str = Field(..., min_length=1)
    code: str = Field(..., min_length=1)
    category_id: Optional[int] = Field(None)

    @field_validator("name")
    @classmethod
    def name_sanitized(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("name cannot be empty")
        return stripped


class ToolUpdate(BaseModel):
    """Update existing tool"""
    tool_id: int
    name: Optional[str] = Field(None, max_length=MAX_TOOL_NAME_LENGTH)
    description: Optional[str] = Field(None)
    code: Optional[str] = Field(None)
    is_active: Optional[bool] = Field(None)
    category_id: Optional[int] = Field(None)

    @field_validator("name")
    @classmethod
    def name_sanitized(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        stripped = v.strip()
        if not stripped:
            raise ValueError("name cannot be empty")
        return stripped


class ToolRemove(BaseModel):
    """Remove tool by ID"""
    tool_id: int


class ToolStatusRequest(BaseModel):
    """Get tool status by ID"""
    tool_id: int


class ToolEnable(BaseModel):
    """Enable a tool"""
    tool_id: int


class ToolDisable(BaseModel):
    """Disable a tool"""
    tool_id: int


# ═══════════════════════════════════════════════════════════════════════════
# KNOWLEDGE MODELS
# ═══════════════════════════════════════════════════════════════════════════

class KnowledgeCreate(BaseModel):
    """Create new knowledge source"""
    name: str = Field(..., min_length=1, max_length=MAX_KNOWLEDGE_NAME_LENGTH)
    content: Optional[str] = Field(None, max_length=50000)
    source_type: str = Field(..., pattern="^(file|url|text|database)$")
    source_path: Optional[str] = Field(None)

    @field_validator("name")
    @classmethod
    def name_sanitized(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("name cannot be empty")
        return stripped


class KnowledgeUpdate(BaseModel):
    """Update existing knowledge source"""
    knowledge_id: int
    name: Optional[str] = Field(None, max_length=MAX_KNOWLEDGE_NAME_LENGTH)
    content: Optional[str] = Field(None, max_length=50000)
    source_path: Optional[str] = Field(None)

    @field_validator("name")
    @classmethod
    def name_sanitized(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        stripped = v.strip()
        if not stripped:
            raise ValueError("name cannot be empty")
        return stripped


class KnowledgeRemove(BaseModel):
    """Remove knowledge source by ID"""
    knowledge_id: int


class KnowledgeStatusRequest(BaseModel):
    """Get knowledge source status by ID"""
    knowledge_id: int


# ═══════════════════════════════════════════════════════════════════════════
# KICKOFF MODELS
# ═══════════════════════════════════════════════════════════════════════════

class KickoffRequest(BaseModel):
    """Submit crew for execution"""
    crew_id: int
    inputs: Optional[Dict[str, Any]] = Field(default_factory=dict)
    async_run: bool = Field(False)


class KickoffStopRequest(BaseModel):
    """Stop running kickoff"""
    kickoff_id: int


class KickoffStatusRequest(BaseModel):
    """Get kickoff status by ID"""
    kickoff_id: int


class KickoffUpdateRequest(BaseModel):
    """Update a running kickoff (human input, pause, resume, stop)"""
    kickoff_id: int
    action: str = Field(..., pattern="^(provide_human_input|pause|resume|stop)$")
    entry_id: Optional[int] = Field(None)
    answer: Optional[str] = Field(None, max_length=10000)

    @field_validator("answer")
    @classmethod
    def answer_when_human_input(cls, v, info):
        data = info.data
        if data.get("action") == "provide_human_input" and (v is None or len(v.strip()) == 0):
            raise ValueError("answer is required when action is 'provide_human_input'")
        return v


class KickoffFeedbackRequest(BaseModel):
    """Send human feedback to a running kickoff (alias for kickoff/update with action=human_input)"""
    kickoff_id: int
    entry_id: int
    answer: str = Field(..., min_length=1, max_length=10000)



# ═══════════════════════════════════════════════════════════════════════════
# RESULTS MODELS
# ═══════════════════════════════════════════════════════════════════════════

class ResultsFilter(BaseModel):
    """Filter results by criteria"""
    crew_id: Optional[int] = Field(None)
    agent_id: Optional[int] = Field(None)
    status: Optional[str] = Field(None, pattern="^(success|failed|pending|running)$")
    date: Optional[str] = Field(None)  # YYYY-MM-DD for exact date
    date_from: Optional[str] = Field(None)
    date_to: Optional[str] = Field(None)
    limit: int = Field(50, ge=1, le=1000)


class ResultsStatusRequest(BaseModel):
    """Get result status by ID"""
    result_id: int



# ═══════════════════════════════════════════════════════════════════════════
# TEMPLATE MODELS
# ═══════════════════════════════════════════════════════════════════════════

class TemplateCreate(BaseModel):
    """Create new crew template from serialized crew_data"""
    name: str = Field(..., min_length=1, max_length=MAX_CREW_NAME_LENGTH)
    crew_data: Dict[str, Any] = Field(default_factory=dict)
    description: Optional[str] = Field("", max_length=5000)
    source_crew_id: Optional[int] = Field(None)
    category_id: Optional[int] = Field(None)
    is_builtin: Optional[bool] = Field(False)
    is_active: Optional[bool] = Field(True)


class TemplateUpdate(BaseModel):
    """Update existing crew template"""
    template_id: int
    name: Optional[str] = Field(None, max_length=MAX_CREW_NAME_LENGTH)
    description: Optional[str] = Field(None, max_length=5000)
    crew_data: Optional[Dict[str, Any]] = Field(None)
    category_id: Optional[int] = Field(None)
    is_active: Optional[bool] = Field(None)


class TemplateRemove(BaseModel):
    """Remove template by ID"""
    template_id: int


class TemplateStatusRequest(BaseModel):
    """Get template by ID"""
    template_id: int


class CrewExport(BaseModel):
    """Export a live crew into a template"""
    crew_id: int
    template_name: Optional[str] = Field(None, max_length=MAX_CREW_NAME_LENGTH)
    description: Optional[str] = Field(None, max_length=5000)
    remove_after_export: bool = Field(False)


class CrewImport(BaseModel):
    """Import template into a live crew"""
    template_id: int
    new_name: Optional[str] = Field(None, max_length=MAX_CREW_NAME_LENGTH)

# ═══════════════════════════════════════════════════════════════════════════
# RESPONSE MODELS (Common Response Format)
# ═══════════════════════════════════════════════════════════════════════════

class SuccessResponse(BaseModel):
    """Success response with optional data"""
    success: bool = True
    message: str
    data: Optional[Dict[str, Any]] = None


class ErrorResponse(BaseModel):
    """Error response"""
    success: bool = False
    error: str
    details: Optional[str] = None


# ═══════════════════════════════════════════════════════════════════════════
# LIST RESPONSE MODELS
# ═══════════════════════════════════════════════════════════════════════════

class CrewListResponse(BaseModel):
    """Response for crew list"""
    crews: List[Dict[str, Any]]
    total: int


class AgentListResponse(BaseModel):
    """Response for agent list"""
    agents: List[Dict[str, Any]]
    total: int


class TaskListResponse(BaseModel):
    """Response for task list"""
    tasks: List[Dict[str, Any]]
    total: int


class ToolListResponse(BaseModel):
    """Response for tool list"""
    tools: List[Dict[str, Any]]
    total: int


class KnowledgeListResponse(BaseModel):
    """Response for knowledge list"""
    knowledge: List[Dict[str, Any]]
    total: int


class KickoffListResponse(BaseModel):
    """Response for kickoff list"""
    kickoffs: List[Dict[str, Any]]
    total: int


class ResultsListResponse(BaseModel):
    """Response for results list"""
    results: List[Dict[str, Any]]
    total: int
