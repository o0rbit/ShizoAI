# MuM's Initiation Kickoff — MCP Tool Spec

> Status: implementation-ready spec
> Scope: turn `MUMS_INITIATION_MASTER_MCP_TOOL_IDEA.md` into a real, deployable
> MCP server with one tool: `mums_initiation_kickoff`
> Source anchors: `MUMS_INITIATION_MASTER_MCP_TOOL_IDEA.md`,
> `MUMS_CAPABILITY_BUNDLES.yaml`, `MUMS_AGENT_ROSTER_PLAN.md`,
> `MUMS_AGENT_BODY_TEMPLATES.md`, `MUMS_KNOWLEDGE_BASES.md`,
> `MUMS_KB_AGENT_ASSIGNMENT_MATRIX.csv`

---

## 0. Why this tool

The MuM's swarm has 27 crews × 321 agents × 59 KBs. Bootstrapping this by
hand (UI clicking or ad-hoc prompts) will drift immediately. We need one
narrow, deterministic tool that:

- Validates the roster against the 16 invariants
- Validates every required MCP server is reachable
- Reads KBs into agent `knowledge_sources`
- Materializes agents / crews / schedules from importer templates
- Triggers the `MUMS_BOOTSTRAP_VALIDATION` task on success
- Writes a structured bootstrap report

The tool does NOT trade, browse randomly, or mutate unrelated services.

---

## 1. Server placement

### Option A — Add to existing shizoapi MCP

Pros: no new container, immediate ShizoAI integration.
Cons: shizoapi is already large; mixing admin-plane with runtime-plane
violates separation of concerns.

### Option B — New dedicated `mums-admin` MCP server

Pros: clean separation, independent scaling, isolated healthcheck,
can be locked behind stricter network policies.
Cons: one more container in compose.

**Decision: Option B.** Create `addons/auto/mums-admin/` as a new MCP server
following the same pattern as `addons/auto/trading-mcp/`.

### Server layout

```
addons/auto/mums-admin/
├── docker-compose.yaml
├── Dockerfile
├── pyproject.toml
├── README.md
├── app/
│   ├── __init__.py
│   ├── main.py                    # FastMCP server entry
│   ├── config.py                  # env / runtime config
│   ├── tools/
│   │   ├── __init__.py
│   │   ├── initiation_kickoff.py  # mums_initiation_kickoff tool
│   │   ├── bootstrap_validate.py  # mums_bootstrap_validate (helper)
│   │   └── swarm_admin.py         # other admin tools (future)
│   ├── models/
│   │   ├── __init__.py
│   │   ├── input.py               # input schemas
│   │   └── output.py              # output schemas
│   ├── services/
│   │   ├── __init__.py
│   │   ├── roster_validator.py    # 16 invariants from roster_invariants_kb
│   │   ├── mcp_health.py          # MCP server health / tool probe
│   │   ├── kb_loader.py           # KB loader from assets/knowledge/mums/
│   │   ├── importer.py            # agent/crew/schedule writer
│   │   └── reporter.py            # bootstrap report writer
│   └── errors.py                   # typed error hierarchy
└── tests/
    ├── test_initiation_kickoff.py
    ├── test_roster_validator.py
    └── fixtures/
```

### MCPHub registration

In `mcphub` config, register the new server:

```yaml
# addons/auto/mums-admin/docker-compose.yaml
services:
  mums-admin-mcp:
    build: .
    container_name: mums-admin-mcp
    restart: unless-stopped
    environment:
      MUMS_DB_URL: postgresql://postgres:5432/o0rb
      MUMS_SHIZOAI_API: http://shizoapi:8080
      MUMS_MCPHUB_URL: http://mcphub:8080
      MUMS_KB_ROOT: /assets/knowledge/mums
      MUMS_LOG_LEVEL: info
      MUMS_REQUIRED_MCP_SERVERS: "tradeus,hummingbot,quantlib-mcp,alphaarena-mcp,nodeeditor-mcp,papervenue-mcp,broker-mcp,geopolitical-mcp,personas-mcp,sentiment-mcp,akel,terra,rsshub,searxng,elasticsearch,minio,spherion,matrix-synapse,grafana"
    ports:
      - "8085:8085"
    volumes:
      - ../../agent/shizoai-react/assets/knowledge:/assets/knowledge:ro
```

MCPHub tag: `40-mums-admin`.

---

## 2. Tool: `mums_initiation_kickoff`

### 2.1 Signature

```python
@mcp.tool(
    name="mums_initiation_kickoff",
    description=(
        "Bootstrap the MuM's 27-crew / 321-agent swarm from approved "
        "importer templates. Validates 16 roster invariants, every "
        "required MCP server, loads 19 KBs, materializes agents/crews/"
        "schedules, and triggers MUMS_BOOTSTRAP_VALIDATION. "
        "DOES NOT trade. Side-effect: R3 (state write)."
    ),
    input_schema=MUMS_INITIATION_INPUT,
    output_schema=MUMS_INITIATION_OUTPUT,
    side_effect_class="R3_state_write",
    owner_crew="MUMS-C-M-12 HermesExternalOrchestrator",
    owner_agent="MUMS-A-M-12-04 HermesPlanTaskLauncher",
    requires_cosign_crews=["MUMS-C-M-02 ComplianceSecurity"],
    min_operator_clearance=3,
    scheduleable=False,
    fail_mode="critical",
)
async def mums_initiation_kickoff(params: MUMS_INITIATION_INPUT) -> MUMS_INITIATION_OUTPUT:
    ...
```

### 2.2 Input schema

```python
# app/models/input.py
from pydantic import BaseModel, Field, conint, constr
from typing import Literal, Optional, List, Dict, Any
from enum import Enum

class SchedulePolicy(str, Enum):
    NONE = "none"
    ONCE = "once"
    DAILY = "daily"
    MARKET_HOURS = "market-hours"
    CUSTOM = "custom"

class RiskMode(str, Enum):
    LOCKED = "locked"
    PAPER_ONLY = "paper-only"
    GATED_LIVE = "gated-live"

class ModelTiers(BaseModel):
    light: str = Field(..., description="Model slug for `light` tier")
    standard: str = Field(..., description="Model slug for `standard` tier")
    heavy: str = Field(..., description="Model slug for `heavy` tier")

class MUMS_INITIATION_INPUT(BaseModel):
    # Identity
    task_prompt: constr(min_length=10, max_length=2000) = Field(
        ..., description="Human-readable intent for this bootstrap run"
    )
    template_set: str = Field(
        default="mums-v0.1-megalodon",
        description="Template set name (must exist in importer registry)"
    )

    # Model routing
    default_llm: str = Field(..., description="Fallback model for all agents")
    model_tiers: ModelTiers = Field(..., description="Model tier routing hints")

    # MCP server health gate
    enabled_mcp_servers: List[constr(strip_whitespace=True, min_length=1)] = Field(
        default_factory=lambda: [
            "tradeus", "hummingbot", "quantlib-mcp", "alphaarena-mcp",
            "nodeeditor-mcp", "papervenue-mcp", "broker-mcp",
            "geopolitical-mcp", "personas-mcp", "sentiment-mcp",
            "akel", "terra", "rsshub", "searxng", "elasticsearch",
            "minio", "spherion", "matrix-synapse", "grafana",
        ],
        description="Expected server IDs; kickoff verifies presence + tool surface"
    )

    # Mutation gate
    dry_run: bool = Field(
        default=True,
        description="Preview crew/agent/task mutations without writing"
    )
    apply: bool = Field(
        default=False,
        description="Must be true to commit writes; dry_run=false + apply=true required"
    )
    force_apply: bool = Field(
        default=False,
        description="Bypass the gated-live check; requires clearance 3"
    )

    # Schedule + risk
    schedule_policy: SchedulePolicy = Field(default=SchedulePolicy.NONE)
    schedule_cron: Optional[str] = Field(default=None, description="Required if schedule_policy=CUSTOM")
    schedule_tz: str = Field(default="Europe/Berlin")
    risk_mode: RiskMode = Field(default=RiskMode.LOCKED)

    # Reporting
    report_room: str = Field(
        ..., description="Matrix room ID/topic for bootstrap report"
    )
    operator_id: str = Field(..., description="Operator user ID (clearance check)")

    # Optional
    helge_v1_migration: bool = Field(
        default=False, description="Migrate from Helge v1 first"
    )
    force_override_missing_kbs: bool = Field(
        default=False, description="Continue if KBs missing (NOT recommended)"
    )
```

### 2.3 Output schema

```python
# app/models/output.py
from pydantic import BaseModel, Field
from typing import List, Dict, Any, Literal
from datetime import datetime

class MCPServerHealth(BaseModel):
    server_id: str
    reachable: bool
    tool_count: int
    missing_tools: List[str] = Field(default_factory=list)
    latency_ms: int

class InvariantResult(BaseModel):
    invariant_id: str
    description: str
    status: Literal["PASS", "FAIL", "WARN"]
    detail: str

class KBLoadResult(BaseModel):
    kb_slug: str
    loaded: bool
    path: str
    bytes: int
    error: Optional[str] = None

class AgentMutation(BaseModel):
    agent_id: str
    crew_id: str
    action: Literal["created", "updated", "skipped", "rejected"]
    reason: Optional[str] = None

class CrewMutation(BaseModel):
    crew_id: str
    action: Literal["created", "updated", "skipped"]
    agent_count: int

class ScheduleMutation(BaseModel):
    schedule_id: str
    action: Literal["created", "updated", "skipped"]
    cron: str

class DeniedRequest(BaseModel):
    agent_id: Optional[str] = None
    crew_id: Optional[str] = None
    tool: Optional[str] = None
    reason: str
    severity: Literal["info", "warn", "block"]

class MUMS_INITIATION_OUTPUT(BaseModel):
    # Identity
    run_id: str = Field(..., description="Unique run ID (UUIDv7)")
    started_at: datetime
    finished_at: datetime
    dry_run: bool

    # Verdict
    verdict: Literal["PASS", "SOFT_REJECT", "REJECT"]
    next_required_action: str

    # Counts
    agents_created: int = 0
    agents_updated: int = 0
    agents_skipped: int = 0
    agents_rejected: int = 0
    crews_created: int = 0
    crews_updated: int = 0
    schedules_created: int = 0

    # Health
    mcp_server_health: List[MCPServerHealth]
    missing_mcp_servers: List[str] = Field(default_factory=list)
    missing_mcp_tools: Dict[str, List[str]] = Field(default_factory=dict)

    # Invariants
    invariants: List[InvariantResult]

    # KBs
    kbs_loaded: List[KBLoadResult]
    kbs_missing: List[str] = Field(default_factory=list)

    # Mutations
    agent_mutations: List[AgentMutation]
    crew_mutations: List[CrewMutation]
    schedule_mutations: List[ScheduleMutation]

    # Models
    model_allocation: Dict[str, int] = Field(
        default_factory=dict,
        description="Count per tier: {light: N, standard: N, heavy: N}"
    )

    # Schedule
    schedule_summary: List[ScheduleMutation] = Field(default_factory=list)

    # Denied
    denied_requests: List[DeniedRequest] = Field(default_factory=list)

    # Migration
    helge_v1_migrated: bool = False
    helge_v1_agents_promoted: int = 0

    # Bootstrap task
    bootstrap_validation_task_id: Optional[str] = None
    bootstrap_validation_task_status: Optional[str] = None

    # Report
    report_room: str
    report_message_id: Optional[str] = None
    audit_chain_hash: Optional[str] = None
```

---

## 3. Implementation

### 3.1 Server entry

```python
# app/main.py
import asyncio
from fastmcp import FastMCP
from app.tools import initiation_kickoff, bootstrap_validate
from app.config import settings

mcp = FastMCP(
    name="mums-admin",
    version="0.1.0",
    description="MuM's administration plane: bootstrap, validate, migrate.",
)

# Register tools
mcp.add_tool(initiation_kickoff.mums_initiation_kickoff)
mcp.add_tool(bootstrap_validate.mums_bootstrap_validate)

if __name__ == "__main__":
    asyncio.run(
        mcp.run(
            transport="sse",
            host=settings.MUMS_HOST,
            port=settings.MUMS_PORT,
        )
    )
```

### 3.2 Tool implementation (skeleton)

```python
# app/tools/initiation_kickoff.py
import logging
from datetime import datetime, timezone
from uuid import uuid7
from app.models.input import MUMS_INITIATION_INPUT
from app.models.output import (
    MUMS_INITIATION_OUTPUT, MCPServerHealth, InvariantResult,
    KBLoadResult, AgentMutation, CrewMutation, ScheduleMutation,
    DeniedRequest,
)
from app.services.roster_validator import RosterValidator
from app.services.mcp_health import MCPHealthProbe
from app.services.kb_loader import KBLoader
from app.services.importer import Importer
from app.services.reporter import Reporter
from app.errors import (
    MUMSGuardrailViolation, MUMSMissingServer, MUMSInvariantBreach,
)

log = logging.getLogger("mums.initiation_kickoff")

async def mums_initiation_kickoff(params: MUMS_INITIATION_INPUT) -> MUMS_INITIATION_OUTPUT:
    """Main tool entry. See docstring at module level."""
    run_id = str(uuid7())
    started_at = datetime.now(timezone.utc)
    log.info(f"[{run_id}] starting initiation_kickoff dry_run={params.dry_run}")

    # ============ Step 0: Guardrails ============
    if not params.dry_run and not params.apply:
        raise MUMSGuardrailViolation(
            "dry_run=false requires apply=true; refusing to commit"
        )
    if params.apply and params.risk_mode == RiskMode.GATED_LIVE and not params.force_apply:
        raise MUMSGuardrailViolation(
            "Cannot apply with risk_mode=gated-live unless force_apply=true"
        )

    # ============ Step 1: Verify operator clearance ============
    operator = await lookup_operator(params.operator_id)
    if operator.clearance_level < 3:
        raise MUMSGuardrailViolation(
            f"Operator {params.operator_id} clearance {operator.clearance_level} < 3"
        )

    # ============ Step 2: Probe every required MCP server ============
    health_probe = MCPHealthProbe()
    server_health: list[MCPServerHealth] = []
    missing_servers: list[str] = []
    missing_tools: dict[str, list[str]] = {}

    for sid in params.enabled_mcp_servers:
        try:
            h = await health_probe.probe(sid, expected_tools=EXPECTED_TOOLS.get(sid, []))
            server_health.append(h)
            if not h.reachable:
                missing_servers.append(sid)
            if h.missing_tools:
                missing_tools[sid] = h.missing_tools
        except Exception as e:
            log.error(f"[{run_id}] probe failed for {sid}: {e}")
            missing_servers.append(sid)

    # ============ Step 3: Validate roster invariants ============
    validator = RosterValidator(template_set=params.template_set)
    inv_results = await validator.run_all()
    hard_fails = [i for i in inv_results if i.status == "FAIL"]
    soft_fails = [i for i in inv_results if i.status == "WARN"]

    if hard_fails:
        return MUMS_INITIATION_OUTPUT(
            run_id=run_id,
            started_at=started_at,
            finished_at=datetime.now(timezone.utc),
            dry_run=params.dry_run,
            verdict="REJECT",
            next_required_action="Fix hard invariant fails before retry",
            mcp_server_health=server_health,
            missing_mcp_servers=missing_servers,
            missing_mcp_tools=missing_tools,
            invariants=inv_results,
            kbs_loaded=[],
            agent_mutations=[],
            crew_mutations=[],
            schedule_mutations=[],
            report_room=params.report_room,
        )

    # ============ Step 4: Load KBs ============
    kb_loader = KBLoader(root_path=settings.MUMS_KB_ROOT)
    kbs_loaded = await kb_loader.load_all()
    kbs_missing = [k.kb_slug for k in kbs_loaded if not k.loaded]

    if kbs_missing and not params.force_override_missing_kbs:
        log.warning(f"[{run_id}] missing KBs: {kbs_missing}")

    # ============ Step 5: Helge v1 migration (optional) ============
    helge_migrated = False
    helge_promoted = 0
    if params.helge_v1_migration:
        from app.services.migration import HelgeV1Migrator
        migrator = HelgeV1Migrator()
        if not params.dry_run and params.apply:
            helge_promoted = await migrator.run()
            helge_migrated = True

    # ============ Step 6: Materialize agents / crews / schedules ============
    importer = Importer(
        template_set=params.template_set,
        dry_run=params.dry_run,
        apply=params.apply,
        model_tiers=params.model_tiers,
    )
    agent_mutations, crew_mutations, schedule_mutations = await importer.run_all()

    # ============ Step 7: Model allocation summary ============
    from collections import Counter
    model_allocation = Counter(a.tier for a in agent_mutations if a.action == "created")

    # ============ Step 8: Trigger MUMS_BOOTSTRAP_VALIDATION ============
    bootstrap_task_id = None
    bootstrap_task_status = None
    if not params.dry_run and params.apply:
        from app.services.task_launcher import TaskLauncher
        launcher = TaskLauncher()
        bootstrap_task_id = await launcher.launch(
            task_id="MUMS_BOOTSTRAP_VALIDATION",
            run_id=run_id,
            schedule_policy=params.schedule_policy,
            cron=params.schedule_cron,
            tz=params.schedule_tz,
        )
        bootstrap_task_status = "launched"

    # ============ Step 9: Write report ============
    report = Reporter(params.report_room)
    audit_hash = None
    report_msg_id = None
    if not params.dry_run and params.apply:
        audit_hash = await report.append_audit(...)
        report_msg_id = await report.post_matrix(...)

    # ============ Step 10: Final verdict ============
    if soft_fails:
        verdict = "SOFT_REJECT"
        next_action = "Review soft warnings; manually override to proceed"
    else:
        verdict = "PASS"
        next_action = "Bootstrap complete; monitor MUMS_BOOTSTRAP_VALIDATION"

    return MUMS_INITIATION_OUTPUT(
        run_id=run_id,
        started_at=started_at,
        finished_at=datetime.now(timezone.utc),
        dry_run=params.dry_run,
        verdict=verdict,
        next_required_action=next_action,
        mcp_server_health=server_health,
        missing_mcp_servers=missing_servers,
        missing_mcp_tools=missing_tools,
        invariants=inv_results,
        kbs_loaded=kbs_loaded,
        kbs_missing=kbs_missing,
        agent_mutations=agent_mutations,
        crew_mutations=crew_mutations,
        schedule_mutations=schedule_mutations,
        model_allocation=dict(model_allocation),
        helge_v1_migrated=helge_migrated,
        helge_v1_agents_promoted=helge_promoted,
        bootstrap_validation_task_id=bootstrap_task_id,
        bootstrap_validation_task_status=bootstrap_task_status,
        report_room=params.report_room,
        report_message_id=report_msg_id,
        audit_chain_hash=audit_hash,
    )
```

### 3.3 Roster validator

```python
# app/services/roster_validator.py
from app.models.output import InvariantResult
from app.errors import MUMSInvariantBreach

class RosterValidator:
    def __init__(self, template_set: str):
        self.template_set = template_set

    async def run_all(self) -> list[InvariantResult]:
        results = []
        results.append(await self._check_27_crews())
        results.append(await self._check_321_agents())
        results.append(await self._check_tier_distribution())
        results.append(await self._check_963_activations())
        results.append(await self._check_xcrew_cap_3())
        results.append(await self._check_no_r4_on_t1())
        results.append(await self._check_no_r4_on_t2())
        results.append(await self._check_r4_only_on_m06())
        results.append(await self._check_r5_only_on_m12())
        results.append(await self._check_tool_caps_per_agent())
        results.append(await self._check_tool_caps_per_crew())
        results.append(await self._check_tool_caps_per_task())
        results.append(await self._check_no_forbidden_tools())
        results.append(await self._check_bundle_coverage())
        results.append(await self._check_crew_role_coverage())
        results.append(await self._check_veto_chain_complete())
        results.append(await self._check_kill_switch_reachable())
        return results

    async def _check_27_crews(self) -> InvariantResult:
        # Load from importer registry
        crews = await load_crews(self.template_set)
        if len(crews) != 27:
            return InvariantResult(
                invariant_id="crews_27",
                description="Total crew count must equal 27",
                status="FAIL",
                detail=f"got {len(crews)}"
            )
        return InvariantResult("crews_27", "...", "PASS", "27 crews")

    # ... 15 more checks
```

### 3.4 MCP health probe

```python
# app/services/mcp_health.py
import httpx
from app.models.output import MCPServerHealth

EXPECTED_TOOLS = {
    "tradeus": ["get_current_price", "place_smart_order", ...],
    "hummingbot": ["hummingbot_status", ...],
    "quantlib-mcp": ["ql_discount_factor", "ql_heston_price_european", ...],
    # ... 19 servers total
}

class MCPHealthProbe:
    async def probe(self, server_id: str, expected_tools: list[str]) -> MCPServerHealth:
        url = MCP_URLS[server_id]
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                # List tools endpoint
                resp = await client.get(f"{url}/tools")
                resp.raise_for_status()
                tools = resp.json().get("tools", [])
                tool_names = [t["name"] for t in tools]
                missing = [t for t in expected_tools if t not in tool_names]
                return MCPServerHealth(
                    server_id=server_id,
                    reachable=True,
                    tool_count=len(tool_names),
                    missing_tools=missing,
                    latency_ms=int(resp.elapsed.total_seconds() * 1000),
                )
        except Exception:
            return MCPServerHealth(
                server_id=server_id,
                reachable=False,
                tool_count=0,
                missing_tools=expected_tools,
                latency_ms=0,
            )

MCP_URLS = {
    "tradeus": os.environ["MUMS_TRADEUS_URL"],
    "hummingbot": os.environ["MUMS_HUMMINGBOT_URL"],
    # ...
}
```

### 3.5 KB loader

```python
# app/services/kb_loader.py
import os
from pathlib import Path
from app.models.output import KBLoadResult

class KBLoader:
    def __init__(self, root_path: str):
        self.root = Path(root_path)
        self.expected_kbs = [
            "numerology_mums_kb", "owner_veto_chain_kb",
            "escalation_policy_kb", "operator_discipline_kb",
            "bundle_tool_resolution_kb", "roster_invariants_kb",
            "kill_switch_protocol_kb", "audit_redaction_kb",
            "hermes_skill_sheet_kb", "model_tier_policy_kb",
            # Helge v1 KBs (assumed already loaded)
        ]

    async def load_all(self) -> list[KBLoadResult]:
        results = []
        for slug in self.expected_kbs:
            path = self.root / f"{slug}.md"
            if not path.exists():
                results.append(KBLoadResult(
                    kb_slug=slug, loaded=False,
                    path=str(path), bytes=0, error="not found"
                ))
                continue
            try:
                content = path.read_bytes()
                results.append(KBLoadResult(
                    kb_slug=slug, loaded=True,
                    path=str(path), bytes=len(content), error=None
                ))
            except Exception as e:
                results.append(KBLoadResult(
                    kb_slug=slug, loaded=False,
                    path=str(path), bytes=0, error=str(e)
                ))
        return results
```

### 3.6 Importer

```python
# app/services/importer.py
from app.models.output import AgentMutation, CrewMutation, ScheduleMutation
from app.models.input import MUMS_INITIATION_INPUT

class Importer:
    def __init__(self, template_set, dry_run, apply, model_tiers):
        self.template_set = template_set
        self.dry_run = dry_run
        self.apply = apply
        self.model_tiers = model_tiers

    async def run_all(self):
        # Load roster from templates
        roster = await load_roster(self.template_set)
        # Filter to apply set (denied high-risk removed)
        denied = []
        agents_to_create = []
        for agent in roster.agents:
            if self._is_denied(agent):
                denied.append(DeniedRequest(
                    agent_id=agent.id, reason="high-risk denied"
                ))
                continue
            agents_to_create.append(agent)

        # Materialize agents
        agent_mutations = []
        for agent in agents_to_create:
            if self.dry_run:
                agent_mutations.append(AgentMutation(
                    agent_id=agent.id, crew_id=agent.crew,
                    action="created",  # dry-run pretends create
                    reason="dry_run"
                ))
            elif self.apply:
                result = await write_agent(agent, self.model_tiers)
                agent_mutations.append(AgentMutation(
                    agent_id=agent.id, crew_id=agent.crew,
                    action=result.action, reason=result.reason
                ))

        # Crews
        crew_mutations = []
        for crew in roster.crews:
            crew_mutations.append(CrewMutation(
                crew_id=crew.id, action="created", agent_count=len(crew.agents)
            ))

        # Schedules
        schedule_mutations = []
        if params.schedule_policy != "none":
            schedule_mutations.append(ScheduleMutation(
                schedule_id="mums-daily-digest", action="created",
                cron=self._build_cron(params)
            ))
            # ... etc

        return agent_mutations, crew_mutations, schedule_mutations

    def _is_denied(self, agent) -> bool:
        # Reject agents with R4/R5 tools if not on Tier-3 owner
        if agent.role not in ("owner", "gatekeeper", "veto_cosigner"):
            for bundle in agent.bundles:
                if bundle.sec in ("R4_execution_market", "R5_admin_shell_or_system"):
                    return True
        return False
```

---

## 4. Error hierarchy

```python
# app/errors.py
class MUMSError(Exception):
    """Base for all MuM's admin errors."""
    pass

class MUMSGuardrailViolation(MUMSError):
    """Operator / dry_run / apply / clearance guardrail violated."""
    pass

class MUMSMissingServer(MUMSError):
    """Required MCP server not reachable."""
    def __init__(self, server_id: str):
        self.server_id = server_id
        super().__init__(f"Required MCP server not reachable: {server_id}")

class MUMSInvariantBreach(MUMSError):
    """Roster invariant hard fail."""
    def __init__(self, invariant_id: str, detail: str):
        self.invariant_id = invariant_id
        self.detail = detail
        super().__init__(f"Invariant {invariant_id} breached: {detail}")

class MUMSImportError(MUMSError):
    """Importer write failed."""
    pass

class MUMSKBLoadError(MUMSError):
    """KB load failed (and not force_override_missing_kbs)."""
    pass
```

---

## 5. Test scenarios

### 5.1 Happy path (dry_run=true)

```python
async def test_happy_path_dry_run():
    params = MUMS_INITIATION_INPUT(
        task_prompt="Bootstrap MuM's swarm for paper-only Q3 trading",
        template_set="mums-v0.1-megalodon",
        default_llm="anthropic/claude-sonnet-4",
        model_tiers=ModelTiers(
            light="anthropic/claude-haiku-4",
            standard="anthropic/claude-sonnet-4",
            heavy="anthropic/claude-opus-4",
        ),
        enabled_mcp_servers=DEFAULT_SERVERS,
        dry_run=True,  # CRITICAL
        apply=False,
        risk_mode=RiskMode.PAPER_ONLY,
        report_room="!mums-bootstrap:o0rb",
        operator_id="helge",
    )
    out = await mums_initiation_kickoff(params)
    assert out.verdict in ("PASS", "SOFT_REJECT")
    assert out.dry_run is True
    assert out.agents_created == 321
    assert len(out.mcp_server_health) == len(DEFAULT_SERVERS)
    assert all(h.reachable for h in out.mcp_server_health)
```

### 5.2 Apply path (paper-only)

```python
async def test_apply_paper_only():
    params = MUMS_INITIATION_INPUT(
        ...,
        dry_run=False,
        apply=True,
        risk_mode=RiskMode.PAPER_ONLY,
        report_room="!mums-bootstrap:o0rb",
        operator_id="helge",
    )
    out = await mums_initiation_kickoff(params)
    assert out.verdict == "PASS"
    assert out.agents_created == 321
    assert out.bootstrap_validation_task_id is not None
    assert out.audit_chain_hash is not None
```

### 5.3 Guardrail: dry_run=false without apply

```python
async def test_dry_run_false_without_apply_raises():
    params = MUMS_INITIATION_INPUT(..., dry_run=False, apply=False)
    with pytest.raises(MUMSGuardrailViolation):
        await mums_initiation_kickoff(params)
```

### 5.4 Missing MCP server

```python
async def test_missing_server_marks_unreachable():
    # Mock health probe to fail for "tradeus"
    out = await mums_initiation_kickoff(params_with_tradeus)
    assert "tradeus" in out.missing_mcp_servers
    assert out.verdict == "REJECT"
```

### 5.5 Hard invariant fail

```python
async def test_321_violation_rejects():
    # Mock importer to return 320 agents
    out = await mums_initiation_kickoff(params)
    fail = next(i for i in out.invariants if i.invariant_id == "agents_321")
    assert fail.status == "FAIL"
    assert out.verdict == "REJECT"
```

### 5.6 R4 violation rejected

```python
async def test_r4_on_tier1_rejects():
    # Inject Tier-1 agent with R4 bundle
    out = await mums_initiation_kickoff(params)
    fail = next(i for i in out.invariants if i.invariant_id == "no_r4_t1")
    assert fail.status == "FAIL"
    # And the agent should be in denied_requests
    assert any(d.agent_id == "MUMS-A-F-XX-YY" for d in out.denied_requests)
```

---

## 6. Kubernetes deployment notes

If the swarm runs in K8s, deploy `mums-admin-mcp` as a Deployment with:

- `imagePullSecret: o0rb-registry`
- `resources`: `requests.cpu=200m`, `limits.cpu=1000m`
- `livenessProbe`: `httpGet /healthz port=8085`
- `readinessProbe`: `httpGet /readyz port=8085`
- Network policy: deny egress except to whitelisted MCP servers + Postgres

---

## 7. Migration from idea to implementation

The Markdown idea (`MUMS_INITIATION_MASTER_MCP_TOOL_IDEA.md`) is now
superseded by this spec. The next step is implementation per §3.

Implementation milestones:

1. **M0 — Skeleton server** (1-2 days)
   - Create `addons/auto/mums-admin/` directory
   - docker-compose.yaml + Dockerfile
   - FastMCP server with health endpoint
   - Empty `mums_initiation_kickoff` tool stub that returns PASS

2. **M1 — Input/output schemas** (1 day)
   - Pydantic models in `app/models/`
   - JSON schema export
   - MCPHub registration

3. **M2 — Roster validator** (2-3 days)
   - 16 invariant checks
   - Mock importer for testing
   - Unit tests

4. **M3 — MCP health probe** (1-2 days)
   - httpx-based probe
   - Expected tools per server
   - Caching layer

5. **M4 — KB loader + reporter** (1-2 days)
   - KB loader from `assets/knowledge/mums/`
   - Matrix report poster
   - Audit chain writer

6. **M5 — Importer + Helge v1 migration** (3-5 days)
   - Agent / crew / schedule writer
   - Migration from `addons/agent/shizoai/assets/crews-new/`
   - KB reference wiring per `MUMS_KB_AGENT_ASSIGNMENT_MATRIX.csv`

7. **M6 — Bootstrap validation task** (1 day)
   - `MUMS_BOOTSTRAP_VALIDATION` task spec (separate file)
   - Post-bootstrap sanity check

8. **M7 — Hardening + tests** (3-5 days)
   - Integration tests
   - E2E happy-path
   - Failure-mode tests
   - Documentation

Total: ~2-3 weeks of focused engineering.

---

## 8. See also

- `MUMS_INITIATION_MASTER_MCP_TOOL_IDEA.md` — original idea (superseded)
- `MUMS_AGENT_ROSTER_PLAN.md` §11 — 16 invariants
- `MUMS_KNOWLEDGE_BASES.md` — KB architecture
- `MUMS_BOOTSTRAP_VALIDATION_TASK.md` — first post-apply task
- `MUMS_CAPABILITY_BUNDLES.yaml` `numerology_model` — 27/321/963