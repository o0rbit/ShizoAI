# MuM's Disaster Recovery Runbook
# Multiple-unified-Master'Swarm / Megalodon planning artifact

> When the swarm breaks, follow this runbook. Severity-driven escalation.

Status: concept draft v0.1
Source anchors: `MUMS_RISK_LIMITS.yaml`, `MUMS_HERMES_SKILL_SHEETS.md` §F,
`kill_switch_protocol_kb`, `audit_redaction_kb`

---

## 0. Severity classification

| Sev | Trigger | Action | Time SLA |
|-----|---------|--------|-----------|
| **SEV-1** | Audit chain integrity break; complete swarm offline; data loss | Full kill-switch + recovery from cold storage | 15 min |
| **SEV-2** | Kill-switch auto-engaged; multiple MCP servers down; data corruption partial | Pause execution + diagnose | 30 min |
| **SEV-3** | Single MCP server down; strategy underperforming; persona conflict | Manual investigation | 2 hours |
| **SEV-4** | Audit warning; performance degradation; non-critical KB missing | Schedule for next review | Next review |

---

## 1. SEV-1: Audit chain integrity break

### Symptoms
- `mums-audit-trail` returns "INTEGRITY_BREAK"
- `mums-rigorous-check` returns FAIL
- Validation task reports `audit_chain_intact: FAIL`
- Recent MUM-STOP events visible in log without operator action

### Immediate actions (first 5 min)

```bash
# 1. Engage global kill-switch via Hermes
# In Hermes chat (operator clearance 3+):
/mums-emergency-stop co_sign="MUM-STOP" flatten=flat-now venue=all

# 2. Force mums-pause-execution (already implied by kill-switch but be sure)
/mums-pause-execution scope=all co_sign="PAUSE-NOW"

# 3. Declare incident
/mums-incident-declare severity=sev1 title="Audit chain integrity break"

# 4. Post to all channels
# (automatic, but verify)
/mums-status format=matrix send_to=all_channels
```

### Investigation (next 15 min)

```bash
# 5. Read the break details
/mums-audit-trail since=now-1h format=json | jq '.breaks[]'

# 6. Check Postgres for missing entries
psql -U mums_admin -d mums_admin -c \
  "SELECT position, hash, prev_hash FROM audit_chain 
   WHERE prev_hash IS NOT NULL 
   ORDER BY position DESC LIMIT 20;"

# 7. Check for cold storage copy
ls -la /var/lib/mums/cold-audit/
# Compare with live /var/lib/mums/audit/
```

### Recovery

```bash
# 8. If cold storage is intact and recent enough:
psql -U mums_admin -d mums_admin -c \
  "SELECT restore_audit_from_cold_archive('2026-07-11')"

# 9. If cold storage is also broken:
# → Manually reconstruct from M-04 (JournalAudit) cold backups
# → Verify each signature with M-02 (AuditChainSigner) keys

# 10. After restoration, validate
/mums-bootstrap-validate | grep audit
# → expect: audit_chain_intact: PASS
```

### Post-incident (next 24 hours)

1. Author postmortem via `mums-incident-close`
2. File lessons-learned to Spherion galaxy
3. Update kill_switch_protocol_kb with any new findings
4. Run `mums-monthly-postmortem` early if incident was severe

---

## 2. SEV-1: Complete swarm offline

### Symptoms
- `mums-status` returns 0/27 alive
- All heartbeats failing
- `mums-emergency-stop` returns no response
- No logs in any crew

### Immediate actions

```bash
# 1. Check core infrastructure
docker ps | grep mums
curl -s http://mcp-hub:8000/health
curl -s http://mums-admin:8090/healthz

# 2. Check Hermes connection
curl -s http://hermes:8080/health

# 3. Check Postgres
psql -U mums_admin -d mums_admin -c "SELECT 1"

# 4. If Postgres is the issue, restart
docker restart mums-admin-postgres
sleep 10
psql -U mums_admin -d mums_admin -c "SELECT count(*) FROM agent_metadata"

# 5. If MCP servers are the issue, restart one by one
for svc in tradeus hummingbot akel terra rsshub searxng elasticsearch minio spherion matrix-synapse grafana; do
  docker restart $svc-mcp
  sleep 5
  curl -sf http://$svc:8000/health && echo "$svc: OK" || echo "$svc: FAIL"
done

# 6. If mums-admin is the issue, restart
docker restart mums-admin-mcp
sleep 5
curl -sf http://mums-admin:8090/healthz
```

### Recovery

```bash
# 7. Re-bootstrap swarm
/mums-bootstrap-init apply=true risk_mode=paper-only

# 8. Verify all crews alive
/mums-status scope=swarm

# 9. Run validation task
/mums-bootstrap-validate

# 10. If validation passes, restore risk mode
# (manual edit to MUMS_OPERATOR_PERSONAS.yaml)
```

---

## 3. SEV-2: Kill-switch auto-engaged

### Symptoms
- `mums-status` shows killed=true
- Trading halted but no operator action
- High drawdown (> 18% in 1h) was the trigger
- Or VaR breach > 2×

### Immediate actions (first 10 min)

```bash
# 1. Confirm kill-switch is engaged
/mums-status | grep killed

# 2. Get the incident ID
/mums-incident-list severity=sev1 since=now-1h

# 3. Read the timeline
/mums-incident-replay <incident_id>

# 4. Decide: continue killed (wait), or attempt resume
# Most likely: continue killed, let positions settle
```

### Diagnosis

```bash
# 5. Check what caused the kill
/mums-trace decision_id=<kill_trigger>

# 6. Verify no orphan positions
/mums-execution-health since=kill_event

# 7. Verify audit chain intact
/mums-audit-trail since=kill_event format=json
```

### Recovery (only if cause is resolved)

```bash
# 8. Run blast-radius
/mums-blast-radius proposed_action=resume_execution

# 9. If blast-radius GREEN, attempt resume (clearance 3+)
/mums-resume-execution co_sign="RESUME-RISKED" \
  blast_radius_check=true

# 10. If blast-radius RED, do not attempt; investigate further
```

---

## 4. SEV-2: Multiple MCP servers down

### Symptoms
- `mums-execution-health` shows > 3 servers unreachable
- Strategy throughput drops
- Error rate in `mums-data-quality` > 5%

### Investigation

```bash
# 1. Identify which servers
/mums-execution-health venue=all

# 2. Check network reachability
for server in $(mums-execution-health --output=json | jq -r '.unreachable[]'); do
  echo "$server:"
  curl -sf http://$server:8000/health
  docker ps | grep $server
done

# 3. Check resource exhaustion
docker stats --no-stream | head -20
```

### Recovery

```bash
# 4. Restart the affected MCP servers
docker restart tradeus-mcp hummingbot-mcp

# 5. If persistent, fall back to paper mode
/mums-schedule risk_mode=paper-only

# 6. Alert operator via Telegram
# (automatic via M-11 CockpitComms)
```

---

## 5. SEV-2: Data corruption partial

### Symptoms
- `mums-data-quality` reports hash mismatches
- Specific KB files cannot be loaded
- Spherion bubbles have wrong embeddings

### Investigation

```bash
# 1. Identify corrupt data
/mums-data-quality feed=all

# 2. Compare with cold backup
md5sum /var/lib/mums/data/*
md5sum /var/lib/mums/cold-backup/*

# 3. Find first divergence
diff <(cd /var/lib/mums/data && find . -type f -exec md5sum {} \; | sort) \
     <(cd /var/lib/mums/cold-backup && find . -type f -exec md5sum {} \; | sort)
```

### Recovery

```bash
# 4. Restore from cold backup (only affected files)
for file in $(diff_files); do
  cp /var/lib/mums/cold-backup/$file /var/lib/mums/data/$file
done

# 5. Verify integrity
/mums-data-quality feed=all

# 6. Restart affected services
docker restart minio spherion-mcp
```

---

## 6. SEV-3: Strategy underperforming

### Symptoms
- Single strategy P&L drop > 5% in 1 week
- Win rate drops > 20% from 3m average
- Sharpe falls below 0.5 for 30 days

### Response

```bash
# 1. Get strategy metrics
/mums-trace strategy_id=X since=now-30d

# 2. Run blast-radius
/mums-blast-radius proposed_action=demote_to_paper strategy_id=X

# 3. If RED or YELLOW, demote to paper
/mums-schedule risk_mode=paper-only strategy_id=X

# 4. Re-run backtest with updated data
/mums-backtest strategy_id=X

# 5. Decide: keep in paper, decommission, or re-tune
```

---

## 7. SEV-3: Persona conflict

### Symptoms
- Operator accidentally changed persona
- Schedule cron fighting persona override
- Persona override keyword triggered

### Response

```bash
# 1. Check current persona
/mums-quiet-hours --show

# 2. Check recent persona changes
/mums-audit-trail actor=operator action=persona_change since=now-24h

# 3. Reset to desired persona
/mums-quiet-hours --persona=quiet

# 4. Verify
/mums-quiet-hours --show
```

---

## 8. SEV-4: KB missing or stale

### Symptoms
- Agent logs "KB not found" warnings
- `mums-knowledge-sync` shows orphans
- KB content outdated

### Response

```bash
# 1. Find missing KB
/mums-knowledge-sync --find-missing

# 2. Restore from git
git checkout origin/main -- addons/agent/shizoai-react/assets/knowledge/mums/<kb>.md

# 3. Restart affected agent
/mums-roster agent_id=MUMS-A-... --restart

# 4. Verify
/mums-knowledge-sync --verify
```

---

## 9. SEV-4: Performance degradation

### Symptoms
- `mums-daily-digest` takes > 5 min
- R4 latency p99 > 5s
- LLM cost > $50/day

### Response

```bash
# 1. Check latency
/mums-execution-health since=now-1h

# 2. Check LLM cost
/mums-llm-budget since=now-24h

# 3. Identify bottleneck (specific agent or MCP server)
# Look at mums-execution-health report

# 4. If MCP server: restart, fall back
# If agent: re-assign tier
# If LLM cost: down-tier agents per MUMS_MODEL_TIER_POLICY_KB
```

---

## 10. Communication templates

### Status update (to all stakeholders)

```
Subject: [MuM's Incident] SEV-X Brief Update — {HH:MM}

Current status: {contained | ongoing | resolved}
Affected services: {list}
Estimated resolution: {time}
Operator actions taken: {list}
Operator actions needed: {list}

Next update in: {N} minutes or on resolution.
```

### Resolution notice

```
Subject: [MuM's Incident] SEV-X RESOLVED — {HH:MM}

Incident: {incident_id}
Duration: {N} minutes
Root cause: {one-line}
Resolution: {one-line}

Postmortem: {link}
Lessons learned: {list}

Swarm status: normal.
```

---

## 11. Postmortem template

After any SEV-1 or SEV-2 incident, file a postmortem within 24 hours:

```markdown
# Postmortem — {Incident Title}

**Incident ID:** {id}
**Severity:** {SEV-X}
**Date:** {YYYY-MM-DD}
**Duration:** {N} minutes
**Author:** {operator}

## Summary
{One paragraph: what happened, what was the impact, how was it resolved}

## Timeline
- {HH:MM} — {event}
- {HH:MM} — {event}
- {HH:MM} — {event}

## Root cause
{One paragraph: technical cause, not blame}

## Resolution
{What we did to fix it}

## Lessons learned
1. {lesson 1}
2. {lesson 2}
3. {lesson 3}

## Action items
- [ ] {action 1} — owner: {name}, due: {date}
- [ ] {action 2} — owner: {name}, due: {date}

## What went well
- {good thing 1}
- {good thing 2}

## What went poorly
- {bad thing 1}
- {bad thing 2}
```

---

## 12. Operator safety checklist

Before any disaster recovery:

- [ ] **Engage kill-switch first.** Don't try to fix while trading.
- [ ] **Verify the diagnosis.** Don't guess — read the audit chain.
- [ ] **Use the lowest risk mode available.** paper-only before gated-live.
- [ ] **Get a second opinion.** If unclear, page the on-call engineer.
- [ ] **File the postmortem.** Even if "obvious" in retrospect.
- [ ] **Update the runbook.** Add what you learned.

---

## See also

- `MUMS_RISK_LIMITS.yaml` — risk events that trigger these scenarios
- `MUMS_HERMES_SKILL_SHEETS.md` §F — kill switch / pause / resume skills
- `MUMS_OPERATOR_PERSONAS.yaml` — persona-aware responses
- `kill_switch_protocol_kb` (mums domain) — engagement protocol
- `audit_redaction_kb` (mums domain) — what gets logged
- `escalation_policy_kb` (mums domain) — Level routing
- `crisis_news_taxonomy_kb` (Helge v1) — crisis classification