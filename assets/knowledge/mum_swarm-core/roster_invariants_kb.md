---
slug: roster_invariants_kb
title: "Roster Invariants KB"
version: 0.1.0
owner_crew: "MUMS-C-M-12 HermesExternalOrchestrator"
owner_agent: "MUMS-A-M-12-05 HermesStateInspector"
update_cadence: "rare"
audience: "initiation-master, validator"
side_effect_class: "R0"
tags: ["mums", "roster", "invariants", "27-321-963"]
managed_by: assets_knowledge_importer
source_anchors:
  - MUMS_CAPABILITY_BUNDLES.yaml
  - MUMS_AGENT_ROSTER_PLAN.md
  - MUMS_HERMES_SKILL_SHEETS.md
---
# Roster Invariants KB

> Source: `MUMS_AGENT_ROSTER_PLAN.md` §2, §11, §15
> Audience: Initiation Master + bootstrap validator + Hermes roster skill
> Owner crew: `MUMS-C-M-12 HermesExternalOrchestrator`
> Update cadence: only on roster reshape

## Purpose

The roster has 16 invariants that the bootstrap validator MUST enforce.
This KB documents them so any agent (or operator) can self-check before
triggering import.

## The 16 invariants

### Hard rejects (must reject import)

1. **`len(agents) == 321`**. Any other count is a hard reject.
2. **`len(crews) == 27`**. Tier-1 (9) + Tier-2 (6) + Tier-3 (12).
3. **`len(activations) <= 963`**. Total cross-crew activations cap.
4. **Tier size invariant**: Tier-1 has 81 agents (9 × 9), Tier-2 has 108
   (6 × 18), Tier-3 has 132 (12 × 11).
5. **Each agent appears in ≤ 3 secondary crews** (the cross-crew
   activation cap).

### Soft rejects (require operator override)

6. **No Tier-1 agent has R4 or R5 in any bundle**.
7. **No Tier-2 agent has R4 or R5 in any bundle**.
8. **R4 only allowed on Tier-3, and only on M-06 ExecutionDesk +
   owner-named agents**.
9. **R5 only allowed on M-12 HermesExternalOrchestrator + M-01/M-02
   veto cosigners**.
10. **Per-agent tool cap**: distinct MCP tools ≤ 25/40/60 by tier.
11. **Per-crew tool cap**: distinct MCP tools ≤ 80/180/200 by tier.
12. **Per-task tool cap**: distinct MCP tools ≤ 30.
13. **Forbidden tool denial**: no agent has any owner-only tool unless
    explicit owner-only assignment on a Tier-3 owner crew.
14. **Bundle coverage**: every agent has ≥ 1 bundle, ≤ 4 bundles.
15. **Crew role coverage**: every agent has a `role` in
    `[owner | worker | gatekeeper | veto_cosigner | reporter |
    heartbeat | consumer]`.

### Warnings (acknowledge but proceed)

16. **Risk approval chain completeness** + **emergency-stop reachability**.

## Validator pseudo-code

```python
def validate(roster) -> Verdict:
    hard_fails = []
    soft_fails = []
    warnings = []

    # Hard rejects
    if len(roster.agents) != 321:
        hard_fails.append(f"agents={len(roster.agents)} != 321")
    if len(roster.crews) != 27:
        hard_fails.append(f"crews={len(roster.crews)} != 27")
    activations = sum(len(a.xcrews) for a in roster.agents)
    if activations > 963:
        hard_fails.append(f"activations={activations} > 963")
    if count_by_tier(roster, "F") != 81:
        hard_fails.append("tier1 != 81")
    if count_by_tier(roster, "C") != 108:
        hard_fails.append("tier2 != 108")
    if count_by_tier(roster, "M") != 132:
        hard_fails.append("tier3 != 132")
    for a in roster.agents:
        if len(a.xcrews) > 3:
            hard_fails.append(f"agent {a.id} has {len(a.xcrews)} > 3 xcrews")

    # Soft rejects
    for a in roster.agents:
        if a.tier in ("F", "C") and any("R4" in b.sec for b in a.bundles):
            soft_fails.append(f"agent {a.id} (tier={a.tier}) has R4")
        if a.tier in ("F", "C") and any("R5" in b.sec for b in a.bundles):
            soft_fails.append(f"agent {a.id} (tier={a.tier}) has R5")
        distinct = len(resolve_effective_tools(a))
        cap = {1: 25, 2: 40, 3: 60}[tier_num(a.tier)]
        if distinct > cap:
            soft_fails.append(f"agent {a.id} has {distinct} > {cap} tools")

    if hard_fails:
        return Verdict.REJECT
    if soft_fails:
        return Verdict.SOFT_REJECT
    return Verdict.PASS
```

## Crew size table

| Tier | Crews | Size per crew | Total |
|------|-------|---------------|-------|
| F-01 MarketDataCrew           | 1 | 9  | 9 |
| F-02 SentimentIntelligence    | 1 | 9  | 9 |
| F-03 TechnicalCharting        | 1 | 9  | 9 |
| F-04 CryptoResearch           | 1 | 9  | 9 |
| F-05 ForexMacroResearch       | 1 | 9  | 9 |
| F-06 MacroResearch            | 1 | 9  | 9 |
| F-07 NewsDesk                 | 1 | 9  | 9 |
| F-08 ResearchMaterialFactory  | 1 | 9  | 9 |
| F-09 DataOps                  | 1 | 9  | 9 |
| C-01 TradeDeskOrchestrator    | 1 | 18 | 18 |
| C-02 QuantResearch            | 1 | 18 | 18 |
| C-03 OptionsQuant             | 1 | 18 | 18 |
| C-04 StrategyBacktest         | 1 | 18 | 18 |
| C-05 AkelForecast             | 1 | 18 | 18 |
| C-06 RiskModeling             | 1 | 18 | 18 |
| M-01 RiskPortfolio            | 1 | 11 | 11 |
| M-02 ComplianceSecurity       | 1 | 11 | 11 |
| M-03 MEVSecurity              | 1 | 11 | 11 |
| M-04 JournalAudit             | 1 | 11 | 11 |
| M-05 MemoryCartographer       | 1 | 11 | 11 |
| M-06 ExecutionDesk            | 1 | 11 | 11 |
| M-07 PaperArena               | 1 | 11 | 11 |
| M-08 StrategyLab              | 1 | 11 | 11 |
| M-09 CausalMesh               | 1 | 11 | 11 |
| M-10 DataOpsMeta              | 1 | 11 | 11 |
| M-11 CockpitComms             | 1 | 11 | 11 |
| M-12 HermesExternalOrchestrator| 1 | 11 | 11 |

## See also

- `numerology_mums_kb` — sphere meanings
- `MUMS_AGENT_ROSTER_PLAN.md` §11 — full validator list