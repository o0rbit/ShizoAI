"""
mums/importer.py — Materializes 27/321 agents + crews + schedules from the
MuM's markdown templates into the shizoai-react database.

Uses the SAME engine (Postgres or SQLite) that the rest of shizoai uses.
No extra DB, no extra container. This is the "apply" path that the auto
seed (seed_builtin_templates.py) takes in dry-run mode by default.
"""
from __future__ import annotations

import json
import logging
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import text
from sqlalchemy.engine import Engine  # noqa: F401

log = logging.getLogger("mums.importer")

# Use the unified parser
_API_DIR = Path(__file__).resolve().parent.parent
if str(_API_DIR) not in sys.path:
    sys.path.insert(0, str(_API_DIR))
from markdown_template_parser import parse_crew_markdown_file  # noqa: E402


class AgentMutation:
    def __init__(self, agent_id: str, crew_id: str, action: str, reason: str = ""):
        self.agent_id = agent_id
        self.crew_id = crew_id
        self.action = action  # created / updated / skipped / rejected
        self.reason = reason

    def to_dict(self) -> Dict[str, str]:
        return {
            "agent_id": self.agent_id, "crew_id": self.crew_id,
            "action": self.action, "reason": self.reason,
        }


class CrewMutation:
    def __init__(self, crew_id: str, action: str, agent_count: int = 0):
        self.crew_id = crew_id
        self.action = action
        self.agent_count = agent_count

    def to_dict(self) -> Dict[str, Any]:
        return {
            "crew_id": self.crew_id, "action": self.action,
            "agent_count": self.agent_count,
        }


class ScheduleMutation:
    def __init__(self, schedule_id: str, action: str, cron: str, tz: str = "Europe/Berlin"):
        self.schedule_id = schedule_id
        self.action = action
        self.cron = cron
        self.tz = tz

    def to_dict(self) -> Dict[str, str]:
        return {
            "schedule_id": self.schedule_id, "action": self.action,
            "cron": self.cron, "tz": self.tz,
        }


class DeniedRequest:
    def __init__(self, agent_id: str = "", crew_id: str = "", tool: str = "",
                 reason: str = "", severity: str = "warn"):
        self.agent_id = agent_id
        self.crew_id = crew_id
        self.tool = tool
        self.reason = reason
        self.severity = severity

    def to_dict(self) -> Dict[str, str]:
        return {
            "agent_id": self.agent_id, "crew_id": self.crew_id,
            "tool": self.tool, "reason": self.reason, "severity": self.severity,
        }


class Importer:
    """Imports 27/321/12 (crews/agents/schedules) into shizoai-react's tables.

    dry_run=True: scan + report, no DB writes.
    apply=True:    write to shizoai tables (entities, agents, tasks, schedules).
    """

    def __init__(
        self,
        engine: "Engine | None",
        templates_dir: Optional[Path] = None,
        target_dir: Optional[Path] = None,
        dry_run: bool = True,
        apply: bool = False,
        model_tiers: Optional[Dict[str, str]] = None,
        risk_mode: str = "paper_only",
    ):
        self.engine = engine
        # Dynamic discovery: scan any mum_swarm/ / mums/ subdir under assets/crews
        if templates_dir is None:
            api_dir = Path(__file__).resolve().parent.parent.parent
            parent_candidates = [
                api_dir / "assets" / "crews",
                api_dir.parent / "assets" / "crews",
                Path("/ShizoAI-Studio/crews"),  # v0.3 (rebranded) RO bind-mount
                Path("/ShizoAI-Studio/workspace/user0/o0rb.code/addons/agent/shizoai/assets/crews"),
                Path("/ShizoAI-Studio/workspace/user0/o0rb.code/addons/agent/shizoai-react/assets/crews"),
                Path("/workspace/user0/o0rb.code/addons/agent/shizoai/assets/crews"),
                Path("/workspace/user0/o0rb.code/addons/agent/shizoai-react/assets/crews"),
            ]
            # v0.3: prefer the most-populated candidate (more crew .md files = newer).
            # Break ties by path priority order.
            best = parent_candidates[0]
            best_count = 0
            for p in parent_candidates:
                if not p.exists():
                    continue
                # Count mum_swarm-*.md crew files
                n = sum(1 for _ in p.glob("mum_swarm/*.md"))
                if n > best_count:
                    best = p
                    best_count = n
            crews_root = best
            # Find the mums/mum_swarm subdir (first match)
            self.templates_dir = crews_root  # store the parent for resolution
            self._crews_root = crews_root
        else:
            self.templates_dir = templates_dir
            self._crews_root = templates_dir
        self.target_dir = target_dir or Path("/ShizoAI-Studio/workspace")
        self.dry_run = dry_run
        self.apply = apply and not dry_run
        self.model_tiers = model_tiers or {}
        self.risk_mode = risk_mode

    def _find_mums_subdir(self) -> Path:
        """Find the first mums/mum_swarm subdir under the crews root."""
        root = self._crews_root
        if not root.exists():
            return root
        # Top-level candidates
        for name in ("mum_swarm", "mums"):
            candidate = root / name
            if candidate.exists():
                return candidate
        # Prefix match
        for sub in sorted(root.iterdir()):
            if sub.is_dir() and (sub.name.startswith("mum_swarm")
                                 or sub.name.startswith("mums-")):
                return sub
        # Fallback: return root (will find 0 .md files but caller can diagnose)
        return root

    async def run_all(self) -> Tuple[
        List[AgentMutation], List[CrewMutation],
        List[ScheduleMutation], List[DeniedRequest],
    ]:
        agent_mutations: List[AgentMutation] = []
        crew_mutations: List[CrewMutation] = []
        schedule_mutations: List[ScheduleMutation] = []
        denied_requests: List[DeniedRequest] = []

        mums_root = self._find_mums_subdir()
        if not mums_root.exists() or not any(mums_root.glob("*.md")):
            log.warning(f"importer: no MuM's crew files found under {mums_root}")

        # 1) Parse all templates. The category is derived from the parent
        # sub-folder name (e.g. mum_swarm), NOT hardcoded.
        category = mums_root.name if mums_root else "uncategorized"
        crews_data: List[Tuple[str, Dict[str, Any]]] = []
        for md_path in sorted(mums_root.glob("*.md")):
            tmpl = parse_crew_markdown_file(md_path, category=category)
            if not tmpl:
                denied_requests.append(DeniedRequest(
                    crew_id=md_path.stem,
                    reason="no agents parsed",
                    severity="warn",
                ))
                continue
            crews_data.append((md_path.stem, tmpl))

        if not self.dry_run and self.apply:
            with self.engine.begin() as conn:
                for crew_slug, tmpl in crews_data:
                    crew_name = tmpl["name"]
                    # Upsert into entities (the shizoai crew table)
                    entity_id = f"crew_mums_{crew_slug}"
                    crew_data_json = json.dumps({
                        "name": crew_name,
                        "goal": tmpl.get("goal", ""),
                        "process": "Process.sequential",
                        "agents": tmpl.get("agents", []),
                        "tasks": tmpl.get("tasks", []),
                        "source": tmpl.get("source", ""),
                        "category": category,
                        "assets_category": category,
                    }, ensure_ascii=False)
                    try:
                        conn.execute(text("""
                            INSERT INTO entities
                                (id, entity_type, data, created_at, updated_at)
                            VALUES
                                (:id, 'crew', CAST(:data AS jsonb), NOW(), NOW())
                            ON CONFLICT (id) DO UPDATE
                            SET data = EXCLUDED.data,
                                updated_at = NOW()
                        """), {"id": entity_id, "data": crew_data_json})
                        crew_mutations.append(CrewMutation(
                            crew_id=crew_slug,
                            action="updated" if self._entity_exists(conn, entity_id) else "created",
                            agent_count=len(tmpl.get("agents", [])),
                        ))
                    except Exception as e:
                        log.warning(f"Crew upsert failed for {crew_slug}: {e}")
                        crew_mutations.append(CrewMutation(crew_slug, "skipped"))
                        denied_requests.append(DeniedRequest(
                            crew_id=crew_slug, reason=f"DB error: {e}",
                            severity="warn",
                        ))

        else:  # dry_run
            for crew_slug, tmpl in crews_data:
                crew_mutations.append(CrewMutation(
                    crew_id=crew_slug, action="dry-run",
                    agent_count=len(tmpl.get("agents", [])),
                ))

        # 2) Schedules (built-in, not from templates)
        default_schedules = [
            ("mums_daily_digest",        "30 8 * * 1-5"),
            ("mums_weekly_strategy",     "0 10 * * 6"),
            ("mums_kill_switch_drill",   "0 2 * * 0"),
            ("mums_monthly_postmortem",  "0 10 1-7 * 0#1"),
        ]
        for sched_id, cron in default_schedules:
            if not self.dry_run and self.apply:
                try:
                    with self.engine.begin() as conn:
                        conn.execute(text("""
                            INSERT INTO schedule
                                (id, cron, tz, target_skill, target_args,
                                 policy, risk_mode, enabled, owner_crew, owner_agent,
                                 description, created_at, updated_at, last_fired_at, next_fire_at)
                            VALUES
                                (:id, :cron, 'Europe/Berlin', 'mums_weekly_strategy',
                                 '{}'::jsonb, 'market_hours', :risk_mode, true,
                                 'MUMS-C-M-12', 'MUMS-A-M-12-01',
                                 :desc, NOW(), NOW(), NULL, NULL)
                            ON CONFLICT (id) DO UPDATE
                            SET cron = EXCLUDED.cron,
                                risk_mode = EXCLUDED.risk_mode,
                                updated_at = NOW()
                        """), {
                            "id": sched_id, "cron": cron,
                            "risk_mode": self.risk_mode,
                            "desc": f"MuM's {sched_id.replace('mums_', '').replace('_', ' ')}",
                        })
                    schedule_mutations.append(ScheduleMutation(
                        sched_id, "upserted", cron,
                    ))
                except Exception as e:
                    log.warning(f"Schedule upsert failed for {sched_id}: {e}")
                    schedule_mutations.append(ScheduleMutation(
                        sched_id, "skipped", cron,
                    ))
            else:
                schedule_mutations.append(ScheduleMutation(
                    sched_id, "dry-run", cron,
                ))

        log.info(
            f"importer: crews={len(crew_mutations)} "
            f"schedules={len(schedule_mutations)} "
            f"denied={len(denied_requests)}"
        )
        return agent_mutations, crew_mutations, schedule_mutations, denied_requests

    @staticmethod
    def _entity_exists(conn, entity_id: str) -> bool:
        row = conn.execute(
            text("SELECT 1 FROM entities WHERE id = :id LIMIT 1"),
            {"id": entity_id},
        ).fetchone()
        return row is not None