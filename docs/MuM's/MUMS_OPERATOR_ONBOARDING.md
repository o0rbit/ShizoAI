# MuM's Operator Onboarding Quick-Start
# Multiple-unified-Master'Swarm / Megalodon planning artifact

> First-time setup guide for new operators of the MuM's swarm.
> Reading time: 30 minutes. Setup time: 2 hours.

---

## 0. Before you start

You need:
- `helge@o0rb` (or equivalent) account with clearance ≥ 3
- Access to `mums-admin` MCP server (deployed)
- Access to Matrix room server
- Access to Grafana (for observability)
- 30 minutes of uninterrupted time

You should have read:
- `MUMS_MULTIPLE_UNIFIED_MASTERSWARM_CONCEPT.md` (overview)
- `MUMS_AGENT_ROSTER_PLAN.md` §2 (27 / 321 / 963 numerology)
- `MUMS_OPERATOR_PERSONAS.yaml` (persona configs)

---

## 1. Verify the swarm is alive (5 min)

```bash
# Check mums-admin health
curl http://mums-admin-mcp:8090/healthz
# → {"status":"ok", "service":"mums-admin", "version":"0.1.0"}

# Check Hermes chat client connection
# In Hermes chat:
/mums-status scope=swarm format=matrix
```

Expected output:
- 27/27 crews alive
- 321/321 agents
- Last heartbeat < 60s
- No kill-switch engaged

If any check fails, **STOP** and check `MUMS_E2E_TEST_RESULTS.json` or run
the E2E test runner:

```bash
python3 MUMS_E2E_TEST_RUNNER.py --phase all
```

---

## 2. Configure your persona (5 min)

Edit `MUMS_OPERATOR_PERSONAS.yaml` and set `default_persona` to your preferred mode.

```yaml
# In MUMS_OPERATOR_PERSONAS.yaml:
default_persona: "quiet"   # or "active" or "crisis"
```

**Choose your persona:**

- **Quiet** (default for new operators): 1 daily digest, weekly review only. Good for first 2 weeks while you learn the swarm.
- **Active**: 3 daily digests + ad-hoc polls. Good when you have time to monitor.
- **Crisis**: Real-time alerts + auto-pause. Only for incidents.

**Recommendation:** Start with `quiet`. Switch to `active` after 2 weeks.

---

## 3. Configure Matrix room (10 min)

The swarm posts to `!mums-digest:o0rb` by default. Create this room in
Matrix Synapse:

```bash
# Via Matrix admin
curl -X POST "http://matrix-synapse:8008/_matrix/client/v3/createRoom" \
  -H "Authorization: Bearer $ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "room_alias_name": "mums-digest",
    "name": "MuM's Daily Digest",
    "topic": "MuM's swarm daily brief",
    "visibility": "private"
  }'

# Invite the mums-bot user
curl -X POST "http://matrix-synapse:8008/_matrix/client/v3/rooms/!mums-digest:o0rb/invite" \
  -H "Authorization: Bearer $ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"user_id": "@mums-bot:o0rb"}'
```

Create also:
- `!mums-incident-{date}:o0rb` (per-incident, auto-created)
- `!mums-weekly:o0rb` (weekly review posts)

---

## 4. Configure notification channels (10 min)

In `MUMS_OPERATOR_PERSONAS.yaml`:

```yaml
# For active persona
telegram_enabled: true
telegram_chat_id: "YOUR_TELEGRAM_CHAT_ID"
email_enabled: true
email_to: "helge@o0rb"
```

For quiet persona, leave both as `false` (Matrix only).

---

## 5. Set your override keyword (5 min)

The default kill-switch keyword is `MUM-STOP`. You can change it:

```yaml
# In MUMS_OPERATOR_PERSONAS.yaml:
override_keyword: "MAMA STOP"   # your personal override
```

You can also add bilingual alternatives:

```yaml
override_keywords_alt: ["MAMA HALT", "STOP ALLES", "MUM STOP"]
```

**Test it** by running `/mums-emergency-stop co_sign="MAMA STOP"` in dry-run
mode (M-12 will accept it, then refuse to commit).

---

## 6. Verify your risk posture (5 min)

Read `MUMS_RISK_LIMITS.yaml` carefully. Pay attention to:

```yaml
portfolio_limits:
  max_drawdown_pct:
    hard_cap: 18
    soft_cap: 12
  var_breach_ratio:
    hard_cap: 2.0
```

These are non-negotiable. The swarm will auto-pause at 18% drawdown.

**If your strategy needs different limits**, you must:
1. Update the YAML
2. Run `/mums-bootstrap-validate` to verify
3. Get co-sign from M-01 + M-02

---

## 7. First daily digest (5 min)

Wait for 08:30 Europe/Berlin (or trigger manually):

```
/mums-daily-digest scope=swarm since=now-24h format=matrix
```

You should see a post in `!mums-digest:o0rb` matching
`MUMS_DAILY_DIGEST_TEMPLATE.md`.

**If the digest doesn't arrive**, check:
1. Is the cron schedule active? `/mums-schedule list`
2. Is mums-daily-digest enabled? `/mums-schedule-pause task_id=mums_daily_digest` to pause/resume
3. Is Matrix reachable? `/mums-world-event-watch scope=matrix`

---

## 8. First weekly review (5 min)

On Saturday at 10:00:

```
/mums-weekly-strategy scope=swarm week=current format=matrix
```

You should see a post in `!mums-digest:o0rb` matching
`MUMS_WEEKLY_STRATEGY_REVIEW_TEMPLATE.md`.

**This is your first decision point**: do you approve any promotion candidates?
Decide before 18:00 Saturday. Otherwise they stay in paper.

---

## 9. First paper trade (10 min)

To verify R4 wiring without risking capital:

```
/mums-schedule risk_mode=paper-only
/mums-blast-radius proposed_action=add_agent
# → should be GREEN since paper-only

# Wait for a paper trade to fire (or trigger one via cron)
# Check fill:
/mums-trace decision_id=auto
```

Expected: paper trade flow from C-01 (ForecastDirector) → C-01-14
(HandoffToExecutionDesk) → M-06 (ExecutionDesk paper mode) → M-04 audit.

**If anything fails**, use the Failure-Mode Runbook:
`MUMS_DISASTER_RECOVERY_RUNBOOK.md`

---

## 10. Common first-week tasks (30 min)

| Task | Command | Frequency |
|------|---------|-----------|
| Check swarm alive | `/mums-status` | Once daily |
| Read digest | (auto) | 08:30 weekdays |
| Read weekly | (auto) | Sat 10:00 |
| Switch persona | `/mums-quiet-hours --persona=active` | As needed |
| Test kill-switch | `/mums-emergency-stop co_sign="MUM-STOP" dry_run=true` | Once |
| Verify audit chain | `/mums-audit-trail since=now-1h` | Once daily |
| Check cost | `/mums-llm-budget since=now-24h` | Once weekly |
| Memory health | `/mums-storage-budget scope=all` | Once weekly |

---

## 11. Operator discipline contract (read this!)

The swarm is designed for **operator discipline**:

- DO: read the daily digest once
- DO: review the weekly strategy on Saturday
- DO: react to escalations within the Level timeout
- DO: use `MUM-STOP` keyword for emergencies
- DO: trust the swarm for paper-only mode
- DON'T: poll `mums-status` more than 4×/day
- DON'T: ask the swarm for trade ideas
- DON'T: micromanage Tier-1 agents
- DON'T: skip the weekly review
- DON'T: override vetoes without incident

If you violate these, the swarm will keep running, but you will lose
the compound benefit of long-term discipline.

---

## 12. Where to get help

- **Swarm issues:** check `/mums-status`, `/mums-trace`, `/mums-incident-declare`
- **Documentation:** `MUMS_KNOWLEDGE_BASES.md` is the index
- **Failure modes:** `MUMS_DISASTER_RECOVERY_RUNBOOK.md`
- **Onboarding issues:** talk to the swarm — use `persona_invocation` to get buffett, munger, or marks opinions on the onboarding process itself

---

## 13. Quick reference card

```
MuM's Swarm Cheat Sheet v0.1.0
================================
PERSONA:
  /mums-quiet-hours --persona=quiet|active|crisis

HEALTH:
  /mums-status                        # swarm alive
  /mums-trace decision_id=X          # trace one decision
  /mums-audit-trail since=now-1h     # audit log

REPORTS:
  /mums-daily-digest                  # 08:30 weekdays
  /mums-weekly-strategy               # Sat 10:00
  /mums-monthly-postmortem            # first Sun of month

EMERGENCY:
  /mums-emergency-stop co_sign="MUM-STOP" flatten=flat-now
  /mums-pause-execution co_sign="PAUSE-NOW"
  /mums-resume-execution co_sign="RESUME-RISKED"

KILL SWITCH OPERATOR: helge@o0rb
MATRIX DIGEST ROOM: !mums-digest:o0rb
```

Print this and keep it next to your monitor.

---

## See also

- `MUMS_OPERATOR_PERSONAS.yaml` — persona configs
- `MUMS_HERMES_SKILL_SHEETS.md` §1 — operator discipline philosophy
- `MUMS_DISASTER_RECOVERY_RUNBOOK.md` — when things go wrong
- `MUMS_RISK_LIMITS.yaml` — non-negotiable risk caps
- `mums_emergency_stop_kb` (hermes-skills) — kill-switch protocol
- `operator_discipline_kb` (mums domain) — philosophy