---
slug: audit_redaction_kb
title: "Audit Redaction KB"
version: 0.1.0
owner_crew: "MUMS-C-M-04 JournalAudit"
owner_agent: "MUMS-A-M-04-08 AuditQueryBuilder"
update_cadence: "rare"
audience: "audit-writers, exporters, journal"
side_effect_class: "R0"
tags: ["mums", "audit", "redaction", "security"]
managed_by: assets_knowledge_importer
source_anchors:
  - MUMS_CAPABILITY_BUNDLES.yaml
  - MUMS_AGENT_ROSTER_PLAN.md
  - MUMS_HERMES_SKILL_SHEETS.md
---
# Audit Redaction KB

> Source: `MUMS_HERMES_SKILL_SHEETS.md` §11 + §G-01
> Audience: every audit writer + Hermes export skill + JournalAudit
> Owner crew: `MUMS-C-M-04 JournalAudit`
> Update cadence: rarely; only on tool surface change

## Purpose

The audit chain captures every action that mutates state or attempts to.
Some of those actions carry sensitive payloads (credentials, raw shell
commands, private mempool data). This KB defines exactly what gets
redacted before write / export / display.

## Redaction classes

### Class 1 — Always redacted (never stored in raw form)

```yaml
always_redacted:
  - field: "args.private_key"
    replacement: "[REDACTED:private_key]"
  - field: "args.api_secret"
    replacement: "[REDACTED:api_secret]"
  - field: "args.password"
    replacement: "[REDACTED:password]"
  - field: "args.token"
    replacement: "[REDACTED:token]"
  - field: "args.seed"
    replacement: "[REDACTED:seed]"
  - field: "args.mnemonic"
    replacement: "[REDACTED:mnemonic]"
```

### Class 2 — Tool arguments for sensitive tools

For the following tools, the full `args` object is replaced with a
metadata-only summary:

```yaml
shell_admin_tools:
  - agent_shell:
      keep: [tool_name, duration_ms, exit_code, side_effect_class]
      drop: [args, stdout, stderr]
  - hermes_execute:
      keep: [tool_name, duration_ms, exit_code, side_effect_class]
      drop: [args, stdout, stderr]
  - mqtt_publish:
      keep: [topic, qos, retain, duration_ms]
      drop: [payload]
  - route_via_private_mempool:
      keep: [tx_data_hash, target_block, duration_ms]
      drop: [tx_data]
  - hermes_kill_switch:
      keep: [event_type, flatten_mode, venue_scope, duration_ms]
      drop: [incident_payload]
```

### Class 3 — Truncated but visible

For the following tools, sensitive sub-fields are redacted but the rest
of the args is visible:

```yaml
truncated_visible:
  - broker_order:
      keep_with_redaction:
        - symbol
        - side
        - amount
        - order_type
        - price
      redact:
        - account_id (replace with last-4 only)
        - vault_path
  - hummingbot_start_bot:
      keep_with_redaction:
        - bot_name
        - strategy
        - exchange
      redact:
        - api_key (replace with hash prefix)
        - api_secret (replace with [REDACTED])
```

### Class 4 — Public / no redaction

Read-only and standard analytics tools are not redacted:

```yaml
public_tools:
  - get_current_price
  - get_historical_candles
  - analyze_orderbook_imbalance
  - calculate_greeks
  - run_strategy_backtest
  - detect_market_regime
  - search, search_by_category, search_on_engines
  - list_*, get_* (most read operations)
```

## Redaction engine

```python
def redact_audit_entry(entry):
    """Returns redacted entry safe for storage/export/display."""

    if entry.tool in ALWAYS_REDACTED_TOOLS:
        return RedactionLevel1(entry)

    if entry.tool in SHELL_ADMIN_TOOLS:
        return RedactionLevel2(entry)

    if entry.tool in TRUNCATED_VISIBLE_TOOLS:
        return RedactionLevel3(entry)

    return entry  # no redaction
```

## Export policy

When exporting audit data via `mums-audit-trail export_to=<sink>`:

- **R0 skills**: full entry visible.
- **R3/R5 skills**: redacted entry visible, with `[REDACTED:*]` markers.
- **Spherion bubbles**: redacted, but bubble graph links intact.
- **Matrix messages**: redacted, summary only.
- **Grafana annotations**: redacted, only metadata.

## Operator override

The operator can request unredacted export via:

```yaml
mums-audit-trail export_to=<sink> override_redaction=true \
  reason="<human-readable>" clearance=3
```

Override requires:

- Operator clearance 3
- Human-readable reason
- Co-sign from M-02 CSO
- Audit entry that records the override itself

## Anti-patterns

- ❌ Storing raw `agent_shell` output in audit.
- ❌ Logging API secrets even temporarily.
- ❌ Exporting unredacted audit to Matrix rooms.
- ❌ Skipping redaction in Grafana annotations.
- ❌ Bypassing override for "just this once".

## See also

- `kill_switch_protocol_kb` — what kill-switch events look like redacted
- `owner_veto_chain_kb` — who can request unredacted export
- `MUMS_HERMES_SKILL_SHEETS.md` §11 — audit entry schema