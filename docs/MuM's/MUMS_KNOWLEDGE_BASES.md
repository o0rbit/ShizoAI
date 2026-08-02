# MuM's Knowledge Base Architecture

> Source: `MUMS_AGENT_BODY_TEMPLATES.md` §6 + `MUMS_HERMES_SKILL_SHEETS.md` §hermes_skill_sheet_kb
> Scope: how all 59 KBs (19 domain + 40 Hermes skills) are organized, owned, loaded
> Owner crew: `MUMS-C-M-12 HermesExternalOrchestrator` + `MUMS-C-M-05 MemoryCartographer`

## Purpose

This file is the single source of truth for the MuM's knowledge base
layer. It documents:

- The directory layout
- The 19 domain KBs (9 Helge v1 + 10 new MuM's)
- The 40 Hermes skill KBs (one per skill sheet)
- How agents and skills load KBs
- The KB↔Agent assignment matrix
- Ownership + update cadence

## Directory layout

```
addons/agent/shizoai-react/assets/knowledge/
├── example-onboarding.md           # (existing) example KB
├── o0rb-glossary.md                # (existing) glossary KB
└── mums/
    ├── numerology_mums_kb.md       # Tesla 3-6-9 / 27 / 321 / 963
    ├── owner_veto_chain_kb.md      # veto co-sign rules
    ├── escalation_policy_kb.md     # Level 0..5 routing
    ├── operator_discipline_kb.md   # Quiet/Active/Crisis personas
    ├── bundle_tool_resolution_kb.md # bundle → tool mapping
    ├── roster_invariants_kb.md     # 16 validator invariants
    ├── kill_switch_protocol_kb.md  # MUM-STOP engagement
    ├── audit_redaction_kb.md       # what gets redacted
    ├── hermes_skill_sheet_kb.md    # index of 40 skill KBs
    ├── model_tier_policy_kb.md     # light/standard/heavy policy
    └── hermes-skills/               # 40 skill KBs (one per skill)
        ├── mums-status_kb.md
        ├── mums-trace_kb.md
        ├── mums-execution-health_kb.md
        ├── ... (40 files total)
        └── mums-world-event-watch_kb.md
```

Total: **59 KBs** (19 domain + 40 skills).

## The 19 domain KBs

### 9 Helge v1 KBs (inherited)

| KB                                       | Owner crew (Helge)        | Purpose                          |
|------------------------------------------|---------------------------|----------------------------------|
| `trading_policy_kb`                      | (PolicyGatekeeper)        | Veto rules, approval gates       |
| `mcp_endpoint_inventory_kb`              | (n/a)                     | MCP servers × tools × ports      |
| `akel_signal_handoff_contract_kb`        | (akel_forecast_crew)       | Akel ↔ ExecutionDesk contract   |
| `mt5_symbol_timeframe_canon_kb`          | (technical_charting_crew)  | MT5 canonical symbols            |
| `persona_invocation_catalog_kb`          | (crypto_research_crew)    | Personas available               |
| `risk_limits_kill_switch_kb`             | (risk_portfolio_crew)     | Limits + kill-switch rules       |
| `broker_venue_capabilities_kb`            | (execution_desk_crew)     | Venue caps                       |
| `data_retention_audit_kb`                | (compliance_security_crew)| Retention rules                  |
| `crisis_news_taxonomy_kb`                | (multiple crews)          | Crisis news taxonomy             |

### 10 new MuM's KBs (created for MuM's expansion)

| KB                            | Owner crew            | Purpose                                   |
|-------------------------------|-----------------------|-------------------------------------------|
| `numerology_mums_kb`          | M-12 HermesExternal   | Tesla 3-6-9 / 27 / 321 / 963               |
| `owner_veto_chain_kb`         | M-02 ComplianceSec    | Veto chain for R4/R5 actions               |
| `escalation_policy_kb`        | M-11 CockpitComms     | Level 0..5 routing                         |
| `operator_discipline_kb`      | M-12 HermesExternal   | Quiet/Active/Crisis personas              |
| `bundle_tool_resolution_kb`   | M-12 HermesExternal   | Bundle → tool resolution algorithm        |
| `roster_invariants_kb`        | M-12 HermesExternal   | 16 bootstrap invariants                    |
| `kill_switch_protocol_kb`     | M-01 RiskPortfolio + M-12 | MUM-STOP / RESUME-RISKED              |
| `audit_redaction_kb`          | M-04 JournalAudit     | 4 redaction classes                       |
| `hermes_skill_sheet_kb`       | M-12 HermesExternal   | Index of 40 skill KBs                      |
| `model_tier_policy_kb`       | M-12 HermesExternal   | light/standard/heavy assignment           |

## The 40 Hermes skill KBs

One KB per skill sheet, auto-generated from `MUMS_HERMES_SKILL_SHEETS.md`.
Each KB contains:

- Skill ID, cluster, side-effect class
- Owner crew, owner agent, cosign crews
- Min operator clearance
- Purpose, inputs, outputs, side effects, guardrails, failure modes
- Example invocation
- Cross-reference to the full skill sheet

## How agents load KBs

At runtime, an agent loads a KB by slug:

```yaml
mums-memory-recall:
  query: "what is the kill-switch protocol?"
  corpus: [spherion, elastic, postgres, minio, all]
  filter: {agent_id: "MUMS-A-M-01-07"}
```

The MemoryCartographer (M-05) resolves the slug to the corresponding
file and returns the content as part of the agent's context.

## KB↔Agent assignment matrix

See: `MUMS_KB_AGENT_ASSIGNMENT_MATRIX.csv`

- 321 agents × 19 KB columns + 6 metadata columns = 25 columns
- 1/0 flag per (agent, KB) pair
- All 19 KBs have ≥ 11 agents referencing them
- Average 4.8 KBs per agent

## KB ownership table

| KB                             | Owner crew           | Update cadence    |
|--------------------------------|----------------------|-------------------|
| trading_policy_kb              | Helge v1             | monthly           |
| mcp_endpoint_inventory_kb      | Helge v1             | on tool change    |
| akel_signal_handoff_contract_kb| Helge v1             | on contract change|
| mt5_symbol_timeframe_canon_kb  | Helge v1             | quarterly         |
| persona_invocation_catalog_kb  | Helge v1             | on persona add    |
| risk_limits_kill_switch_kb     | Helge v1             | on limit change   |
| broker_venue_capabilities_kb   | Helge v1             | on venue add      |
| data_retention_audit_kb        | Helge v1             | on retention rule |
| crisis_news_taxonomy_kb        | Helge v1             | quarterly         |
| numerology_mums_kb             | M-12 HermesExternal  | only on roster reshape |
| owner_veto_chain_kb            | M-02 ComplianceSec   | only on bundle policy change |
| escalation_policy_kb           | M-11 CockpitComms    | rarely            |
| operator_discipline_kb         | M-12 HermesExternal  | monthly review    |
| bundle_tool_resolution_kb      | M-12 HermesExternal  | only on bundle change |
| roster_invariants_kb           | M-12 HermesExternal  | only on roster reshape |
| kill_switch_protocol_kb        | M-01 + M-12          | after every incident |
| audit_redaction_kb             | M-04 JournalAudit    | rarely            |
| hermes_skill_sheet_kb          | M-12 HermesExternal  | on skill deprecation/addition |
| model_tier_policy_kb           | M-12 HermesExternal  | rarely            |
| 40 × mums_<skill>_kb           | M-12 HermesExternal  | only on skill change |

## How Hermes loads a skill KB

When the operator types `/mums-status`:

1. Hermes parses the command → `skill_id = "mums-status"`.
2. Hermes looks up `mums/hermes-skills/mums_status_kb.md`.
3. The KB returns the skill schema + guardrails.
4. Hermes validates inputs against the schema.
5. If R5 co-sign required, Hermes prompts for keyword.
6. If blast-radius required, Hermes runs it first.
7. Skill executes against the swarm.

## How the Initiation Master loads KBs

The Initiation Master (M-12-01) loads multiple KBs during bootstrap:

```yaml
bootstrap_kb_load:
  - numerology_mums_kb          # validate 27/321/963 invariants
  - roster_invariants_kb       # validate 16 bootstrap invariants
  - bundle_tool_resolution_kb  # validate bundle assignments
  - owner_veto_chain_kb        # validate veto chain
  - kill_switch_protocol_kb    # validate kill-switch receiver
  - audit_redaction_kb         # validate audit redaction
  - hermes_skill_sheet_kb      # load all 40 skill KBs
  - model_tier_policy_kb       # validate model tier assignments
  - escalation_policy_kb       # validate escalation routing
```

## How to author a new KB

1. Choose a slug: `<descriptive>_kb.md`.
2. Place in `addons/agent/shizoai-react/assets/knowledge/mums/`.
3. Header structure:
   ```yaml
   # <Title> KB

   > Source: <anchor files>
   > Audience: <which agents/crews>
   > Owner crew: <MUMS-C-...>
   > Update cadence: <when>
   ```
4. Sections: Purpose, Content, Audience, Examples, See also.
5. Add to `MUMS_KB_AGENT_ASSIGNMENT_MATRIX.csv` (regenerate matrix).
6. Commit and trigger container restart for auto-import.

## How to deprecate a KB

1. Mark as deprecated in the KB header.
2. Move to `addons/agent/shizoai-react/assets/knowledge/_deprecated/`.
3. Remove from agent `knowledge_sources`.
4. Regenerate `MUMS_KB_AGENT_ASSIGNMENT_MATRIX.csv`.
5. Commit and document in `MUMS_AGENT_BODY_TEMPLATES.md` §6.3.

## See also

- `MUMS_AGENT_BODY_TEMPLATES.md` §6 — KB wiring rules
- `MUMS_HERMES_SKILL_SHEETS.md` — full skill sheets
- `MUMS_KB_AGENT_ASSIGNMENT_MATRIX.csv` — assignment matrix
- `hermes_skill_sheet_kb.md` — index of all skill KBs