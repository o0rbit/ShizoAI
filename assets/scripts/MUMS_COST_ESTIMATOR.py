#!/usr/bin/env python3
"""
MUMS_COST_ESTIMATOR.py — Estimate daily/monthly LLM costs for the MuM's swarm.

Reads:
  - MUMS_MODEL_TIER_POLICY_KB.md
  - MUMS_OPERATOR_PERSONAS.yaml (schedule overrides)
  - MUMS_SCHEDULE_PRESETS.yaml (cron cadence)
  - MUMS_AGENT_BODY_TEMPLATES.md (321 agent model_tier assignments)

Outputs:
  - Daily cost estimate (per persona: quiet/active/crisis)
  - Monthly cost projection
  - Cost breakdown by tier (light/standard/heavy)
  - Cost breakdown by crew
  - JSON output for downstream tools

Usage:
    python3 MUMS_COST_ESTIMATOR.py [--persona quiet] [--model-prices prices.yaml]
    python3 MUMS_COST_ESTIMATOR.py --json > cost.json
"""
import argparse
import json
import re
import sys
import yaml
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path("/workspace/user0/o0rb.code")
DOCS = ROOT / "addons/agent/shizoai-react/assets/megalodon/docs"
KB_DOCS = DOCS  # same location

DEFAULT_PRICES = {
    # Cost per 1M tokens (input + output average, USD)
    # Defaults are conservative estimates
    "light": {
        "per_1m_tokens": 0.30,    # e.g. claude-haiku
        "avg_call_tokens": 2000,
        "calls_per_day_per_agent": 50,  # conservative
    },
    "standard": {
        "per_1m_tokens": 3.00,    # e.g. claude-sonnet
        "avg_call_tokens": 4000,
        "calls_per_day_per_agent": 30,
    },
    "heavy": {
        "per_1m_tokens": 15.00,   # e.g. claude-opus
        "avg_call_tokens": 8000,
        "calls_per_day_per_agent": 15,
    },
}

# Persona multipliers (how many times more active than quiet)
PERSONA_MULTIPLIERS = {
    "quiet": 1.0,
    "active": 2.5,    # 3 digests, more polls
    "crisis": 6.0,    # every 30 min + real-time alerts
}


def load_templates():
    """Load agent model_tier from MUMS_AGENT_BODY_TEMPLATES.md."""
    path = DOCS / "MUMS_AGENT_BODY_TEMPLATES.md"
    text = path.read_text() if path.exists() else ""
    tier_counts = Counter()
    by_crew = defaultdict(Counter)
    for m in re.finditer(
        r"^#### ([MFC]-\d{2}-\d{2}) `([^`]+)`\n- role: `(\w+)`\n(?:- model_tier: `(\w+)`)?",
        text, re.MULTILINE,
    ):
        short_id = m.group(1)
        crew = short_id.rsplit("-", 1)[0]
        tier = m.group(4) or _default_tier_for_crew(crew)
        tier_counts[tier] += 1
        by_crew[crew][tier] += 1
    return dict(tier_counts), dict(by_crew)


def _default_tier_for_crew(crew_short):
    """Default tier by crew if not explicitly set."""
    tier_char = crew_short[0]
    if tier_char == "F":
        return "light"
    elif tier_char == "C":
        return "standard"
    else:  # M
        return "heavy"


def load_schedules():
    """Load scheduled skill firings from MUMS_SCHEDULE_PRESETS.yaml."""
    path = DOCS / "MUMS_SCHEDULE_PRESETS.yaml"
    if not path.exists():
        return {}
    return yaml.safe_load(path.read_text())


def load_personas():
    """Load operator personas from MUMS_OPERATOR_PERSONAS.yaml."""
    path = DOCS / "MUMS_OPERATOR_PERSONAS.yaml"
    if not path.exists():
        return {"quiet": {}, "active": {}, "crisis": {}}
    data = yaml.safe_load(path.read_text())
    return data.get("personas", {})


def estimate_cron_fires_per_day(schedule_cron: str) -> float:
    """Estimate fires per day from a cron expression.

    Simple heuristic: count minute/hour/day patterns.
    """
    if not schedule_cron:
        return 0.0

    parts = schedule_cron.split()
    if len(parts) != 5:
        return 0.0

    minute, hour, dom, month, dow = parts

    # Daily fires
    if minute == "0" and hour == "*/N":
        try:
            n = int(hour.split("/")[1])
            return 24 / n
        except (ValueError, IndexError):
            pass

    # Common patterns
    if minute == "30" and hour == "8" and dow == "1-5":
        return 1.0  # daily weekdays
    if minute == "0" and hour == "10" and dow == "6":
        return 1.0 / 7  # weekly Saturday
    if minute == "0" and hour == "10" and dow == "SUN#1":
        return 1.0 / 30  # monthly
    if minute == "0" and hour == "2" and "*" in dom:
        return 1.0
    if minute == "0" and hour == "3" and dow == "0":
        return 1.0 / 7
    if minute == "*/N" and hour == "*":
        try:
            n = int(minute.split("/")[1])
            return 24 * 60 / n
        except (ValueError, IndexError):
            pass
    if minute == "*/N" and "9-17" in hour:
        try:
            n = int(minute.split("/")[1])
            return 8 / n  # market hours
        except (ValueError, IndexError):
            pass
    if "/" in minute or "/" in hour or "*" in minute or "*" in hour:
        # Catch-all for "*/N" patterns
        try:
            if minute.startswith("*/"):
                n = int(minute.split("/")[1])
                if "9-17" in hour:
                    return 8 * 60 / n
                elif hour == "*":
                    return 24 * 60 / n
        except (ValueError, IndexError):
            pass

    return 0.0  # unknown pattern


def compute_scheduled_costs(persona: str, schedules_data: dict, prices: dict) -> dict:
    """Compute costs from scheduled skill firings."""
    persona_mult = PERSONA_MULTIPLIERS.get(persona, 1.0)

    total_cost = 0.0
    cost_by_schedule = {}
    fires_per_day = 0.0

    for group_name in ["core_schedules", "market_hours_schedules", "data_schedules", "incident_schedules"]:
        for sched_id, sched in schedules_data.get(group_name, {}).items():
            cron = sched.get("cron", "")
            target_skill = sched.get("target_skill", "")

            # Estimate fires per day
            base_fires = estimate_cron_fires_per_day(cron)
            # Persona multiplier (some schedules disabled in quiet)
            if persona == "quiet" and "intraday" in sched_id:
                fires = 0  # quiet disables intraday
            else:
                fires = base_fires * persona_mult

            # Estimate cost per fire
            # Most scheduled skills use standard or heavy tier
            tier = "heavy" if "monthly" in sched_id else "standard"
            cost_per_fire = (
                prices[tier]["per_1m_tokens"]
                * prices[tier]["avg_call_tokens"]
                / 1_000_000
            )

            schedule_cost = fires * cost_per_fire
            total_cost += schedule_cost
            cost_by_schedule[sched_id] = {
                "fires_per_day": round(fires, 2),
                "tier": tier,
                "cost_per_day": round(schedule_cost, 4),
            }
            fires_per_day += fires

    return {
        "total_cost_per_day": round(total_cost, 4),
        "fires_per_day": round(fires_per_day, 2),
        "by_schedule": cost_by_schedule,
    }


def compute_agent_costs(persona: str, tier_counts: dict, prices: dict) -> dict:
    """Compute per-agent background LLM costs (not from schedules)."""
    persona_mult = PERSONA_MULTIPLIERS.get(persona, 1.0)

    cost_by_tier = {}
    total_cost = 0.0
    total_agents = 0

    for tier, count in tier_counts.items():
        if count == 0:
            continue
        tier_config = prices[tier]
        cost_per_agent_per_day = (
            tier_config["per_1m_tokens"]
            * tier_config["avg_call_tokens"]
            * tier_config["calls_per_day_per_agent"]
            / 1_000_000
        )
        # Persona multiplier
        cost_per_agent_per_day *= persona_mult
        tier_cost = cost_per_agent_per_day * count
        cost_by_tier[tier] = {
            "agent_count": count,
            "cost_per_agent_per_day": round(cost_per_agent_per_day, 4),
            "total_cost_per_day": round(tier_cost, 4),
        }
        total_cost += tier_cost
        total_agents += count

    return {
        "total_cost_per_day": round(total_cost, 4),
        "agent_count": total_agents,
        "by_tier": cost_by_tier,
    }


def compute_total_estimate(persona: str, prices: dict) -> dict:
    """Full cost estimate for a persona."""
    tier_counts, by_crew = load_templates()
    schedules_data = load_schedules()

    scheduled = compute_scheduled_costs(persona, schedules_data, prices)
    agent_bg = compute_agent_costs(persona, tier_counts, prices)

    total_daily = scheduled["total_cost_per_day"] + agent_bg["total_cost_per_day"]
    total_monthly = total_daily * 30

    return {
        "persona": persona,
        "model_tier_assumptions": {
            tier: {
                "per_1m_tokens_usd": prices[tier]["per_1m_tokens"],
                "avg_call_tokens": prices[tier]["avg_call_tokens"],
            }
            for tier in prices
        },
        "agent_count": agent_bg["agent_count"],
        "tier_distribution": tier_counts,
        "scheduled_costs": scheduled,
        "agent_background_costs": agent_bg,
        "total_daily_cost_usd": round(total_daily, 2),
        "total_monthly_cost_usd": round(total_monthly, 2),
        "total_yearly_cost_usd": round(total_monthly * 12, 2),
    }


def main():
    parser = argparse.ArgumentParser(description="MuM's cost estimator")
    parser.add_argument("--persona", choices=["quiet", "active", "crisis", "all"],
                        default="all", help="Operator persona (default: all)")
    parser.add_argument("--json", action="store_true", help="Output JSON")
    parser.add_argument("--prices", type=Path, help="Custom model prices YAML")
    args = parser.parse_args()

    prices = DEFAULT_PRICES
    if args.prices and args.prices.exists():
        prices = yaml.safe_load(args.prices.read_text())

    personas = ["quiet", "active", "crisis"] if args.persona == "all" else [args.persona]
    estimates = {p: compute_total_estimate(p, prices) for p in personas}

    if args.json:
        print(json.dumps(estimates, indent=2))
        return

    # Pretty print
    print("="*70)
    print("MuM's Swarm Cost Estimator")
    print("="*70)
    print()
    for persona, est in estimates.items():
        mult = PERSONA_MULTIPLIERS[persona]
        print(f"Persona: {persona.upper()} (multiplier: {mult}×)")
        print(f"  Agents: {est['agent_count']}")
        print(f"  Tier distribution: {est['tier_distribution']}")
        print(f"  Daily cost:   ${est['total_daily_cost_usd']:.2f}")
        print(f"  Monthly cost: ${est['total_monthly_cost_usd']:.2f}")
        print(f"  Yearly cost:  ${est['total_yearly_cost_usd']:.2f}")
        print(f"  Breakdown:")
        print(f"    Scheduled skills: ${est['scheduled_costs']['total_cost_per_day']:.2f}/day "
              f"({est['scheduled_costs']['fires_per_day']:.1f} fires)")
        print(f"    Agent background: ${est['agent_background_costs']['total_cost_per_day']:.2f}/day")
        print()

    # Comparison table
    if len(estimates) > 1:
        print("="*70)
        print("COMPARISON")
        print("="*70)
        print(f"{'Persona':<10} {'Daily':<10} {'Monthly':<10} {'Yearly':<10}")
        print("-"*70)
        for p, est in estimates.items():
            print(f"{p:<10} ${est['total_daily_cost_usd']:<9.2f} "
                  f"${est['total_monthly_cost_usd']:<9.2f} ${est['total_yearly_cost_usd']:<9.2f}")


if __name__ == "__main__":
    main()