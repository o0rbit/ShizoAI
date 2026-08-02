# MuM's Initiation Master MCP Tool Idea

Status: concept note for later implementation.  
Scope: ShizoAI / Megalodon importer, MuM's 321-agent set, MCP health and model assignment.

## Problem

MuM's will have hundreds of agents, cross-crew activation, many MCP servers, scheduled tasks, model choices and guardrails. If this is bootstrapped by manual UI clicking or broad ad-hoc prompts, the system will drift immediately.

We need one narrow initiation tool that can kick off a controlled bootstrap crew. The tool should not trade, browse randomly or mutate unrelated services. It should only instruct the ShizoAI runtime to instantiate/validate MuM's from importer templates and then report exact failures.

## Proposed MCP tool

Name: `mums_initiation_kickoff`

Owner server: ShizoAI MCP / CrewAI-MuM's admin extension.  
Owner crew: `SwarmAdminImporter`.  
Primary agent: `MUMS-000-InitiationMaster`.

### Input schema

```yaml
mums_initiation_kickoff:
  task_prompt: string              # human/operator intent for this bootstrap run
  template_set: string             # e.g. "mums-v0.1-megalodon"
  default_llm: string              # fallback model for all agents unless policy overrides
  model_tiers:                     # optional model routing hints
    light: string                  # cheap/simple/background agents
    standard: string               # default reasoning agents
    heavy: string                  # high-risk/high-complexity agents
  enabled_mcp_servers: [string]    # expected server IDs; initiation verifies presence
  dry_run: bool                    # default true; preview crew/agent/task mutations
  apply: bool                      # must be true for writes; dry_run=false + apply=true required
  schedule_policy: string          # none | once | daily | market-hours | custom
  risk_mode: string                # locked | paper-only | gated-live
  report_room: string              # Matrix room/ID/topic for bootstrap report
```

### Allowed capabilities

The Initiation Master only receives ShizoAI/admin-plane tools:

- read templates
- validate template schemas
- create/update MuM's agents from approved templates
- assign agent model tiers
- assign capability bundles, not raw tools
- create crews from approved templates
- create initiation/bootstrap tasks
- set schedules using approved schedule policy
- run MCP tool availability checks
- write a bootstrap report to Matrix/Spherion/audit

### Forbidden capabilities

- no `tradeus.place_*`, `execute_*`, `cancel_*`, `close_*`, `modify_*`, `switch_*`
- no broker order/cancel
- no Hummingbot bot mutation unless a separate ExecutionDesk bootstrap approval exists
- no shell/admin execution
- no direct edits to compose/env/variables
- no destructive delete of existing crews/agents without human-confirmed migration mode

## Initiation task behavior

1. Load importer templates for MuM's.
2. Validate 321-agent roster target and cross-crew activation count.
3. Validate every agent has:
   - stable ID
   - primary crew
   - up to 3 cross-crew activations
   - capability bundle list
   - model tier
   - risk/side-effect ceiling
4. Validate expected MCP servers:
   - `tradeus`
   - `hummingbot`
   - `quantlib-mcp`
   - `alphaarena-mcp`
   - `nodeeditor-mcp`
   - `papervenue-mcp`
   - `broker-mcp`
   - `geopolitical-mcp`
   - `personas-mcp`
   - `sentiment-mcp`
   - `akel`
   - `terra`
   - `rsshub`
   - `searxng`
   - `elasticsearch`
   - `minio`
   - `spherion`
   - `matrix-synapse`
   - `grafana`
5. For each MCP server, run read-only health/list-tools check.
6. Report missing servers/tools and suggest exact config fixes; do not guess credentials.
7. In dry-run: output import diff only.
8. In apply mode: create/update approved agents, crews and schedules.
9. Kick off the first initiation crew task: `MUMS_BOOTSTRAP_VALIDATION`.
10. Write a final report with:
    - created/updated/skipped counts
    - missing MCP servers/tools
    - model allocation summary
    - schedule summary
    - denied high-risk capability requests
    - next required human action

## Model tier policy

- `light`: watchers, feed classifiers, low-risk summarizers, heartbeat/report agents.
- `standard`: research, evidence synthesis, strategy commentary, normal technical analysis.
- `heavy`: risk veto, final synthesis, multi-source contradiction resolution, execution handoff review.

The Initiation Master may assign heavy models only to agents whose role requires high judgment. It should not waste heavy models on simple feed ingestion.

## Tool-right policy

The initiation flow assigns `MUMS_CAPABILITY_BUNDLES.yaml` bundle IDs, not raw MCP tools. Runtime access is resolved by bundle + crew + task policy + owner chain.

## Failure mode

If any required MCP server is unavailable or its expected tool surface differs:

- do not silently continue
- mark the affected crews as blocked or degraded
- create a Matrix/Spherion report
- include exact missing server/tool names
- recommend whether the missing capability is optional, degraded, or hard-blocking

## Implementation note

This should become a dedicated ShizoAI/CrewAI admin MCP tool, not a Hermes free-form prompt. Hermes can call it, but ShizoAI owns the actual importer mutation.
