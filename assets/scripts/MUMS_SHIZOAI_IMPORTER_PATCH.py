"""
MUMS_SHIZOAI_IMPORTER_PATCH.py

Patches the ShizoAI `seed_builtin_templates.py` to recognize the MuM's
crew file format. Adds:
  - MuM's-specific fields (knowledge_sources, mums_agent_id, mums_crew_id,
    model_tier, bundles)
  - MuM's default-tasks parsing (`### task_id\ndesc`)
  - Compatibility shim that loads from both `assets/crews/` and
    `assets/crews-new/` (the latter is MuM's canonical location)

Usage:
    # Monkey-patch the seed_builtin_templates module before running
    import seed_builtin_templates
    import mums_importer_patch
    mums_importer_patch.apply(seed_builtin_templates)

Or, as a drop-in replacement (recommended):
    Replace seed_builtin_templates.py with this file (renamed).
    The original logic is preserved; MuM's extensions are added.

Source anchors:
  - MUMS_AGENT_BODY_TEMPLATES.md
  - MUMS_CAPABILITY_BUNDLES.yaml
  - MUMS_KNOWLEDGE_BASES.md
"""
import json
import logging
import os
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

logger = logging.getLogger("mums.importer_patch")

# MuM's-specific frontmatter / fields that aren't in v1
MUMS_EXTRA_FIELDS = [
    "Agent ID",
    "Model tier",
    "Knowledge bases",
    "Default tasks",
    "Goal",
    "Backstory",
]


def parse_mums_crew_file(md_path: Path) -> Optional[Dict[str, Any]]:
    """Parse a MuM's crew file with the new MuM's format.

    Format:
        # TradeDeskOrchestrator (MuM's)

        > Crew ID: `MUMS-C-C-01`
        > Owner MCP: see `MUMS_BUNDLE_TOOL_MAP.yaml`
        > Bundles: `B04_backtest_paper`, `B08_risk_veto`, ...
        > Agent count: 18
        > KBs: `trading_policy_kb`, `mcp_endpoint_inventory_kb`, ...

        ---

        ### `PolicyGatekeeper`

        **Agent ID:** `MUMS-A-C-01-01`
        **Role:** `gatekeeper`
        **Model tier:** `heavy`

        **Goal:**

          1. Validate every handoff candidate against `trading_policy_kb`.
          ...

        **Knowledge bases:**

        - `trading_policy_kb`
        - `mcp_endpoint_inventory_kb`

        **Default tasks:**

        ### `daily_post_mortem_draft`
        Daily post-mortem draft for E-01 digest

        ---
    """
    content = md_path.read_text(encoding="utf-8")

    # Extract crew-level metadata
    title_m = re.search(r"^# (.+)$", content, re.MULTILINE)
    crew_name = title_m.group(1).strip() if title_m else md_path.stem.replace("_", " ").title()
    # Strip "(MuM's)" suffix
    crew_name = re.sub(r"\s*\(MuM.s\)\s*$", "", crew_name).strip()

    crew_id_m = re.search(r"^>\s*Crew ID:\s*`([^`]+)`", content, re.MULTILINE)
    crew_id = crew_id_m.group(1) if crew_id_m else None

    bundles_m = re.search(r"^>\s*Bundles:\s*(.+)$", content, re.MULTILINE)
    bundles_str = bundles_m.group(1).strip() if bundles_m else ""
    bundles = re.findall(r"`([B]\d{2}_\w+)`", bundles_str)

    kbs_m = re.search(r"^>\s*KBs:\s*(.+)$", content, re.MULTILINE)
    kbs_str = kbs_m.group(1).strip() if kbs_m else ""
    crew_kbs = re.findall(r"`(\w+_kb)`", kbs_str)

    count_m = re.search(r"^>\s*Agent count:\s*(\d+)", content, re.MULTILINE)
    agent_count = int(count_m.group(1)) if count_m else 0

    # Extract agents (between --- separators)
    agents: list[dict[str, Any]] = []
    blocks = re.split(r"\n---\n", content)

    for block in blocks[1:]:  # skip pre-content
        if not block.strip().startswith("### `"):
            continue
        agent = _parse_mums_agent_block(block)
        if agent:
            agents.append(agent)

    # Extract tasks (### `task_id`\ndesc)
    tasks = _parse_mums_default_tasks(content)

    if not agents:
        logger.warning(f"  ⚠️ No agents found in {md_path.name} — skip")
        return None

    return {
        "name": crew_name,
        "description": f"MuM's {crew_name} — {agent_count} agents, {len(bundles)} bundles",
        "goal": f"Operate the {crew_name} as MuM's Tier-{crew_id[6] if crew_id else '?'} crew",
        "agents": agents,
        "tasks": tasks,
        "knowledge_sources": crew_kbs,
        "tools": [],  # MuM's uses bundles, not raw tool lists
        "bundles": bundles,
        "mums_crew_id": crew_id,
        "mums_agent_count": agent_count,
        "source": f"mums-md:{md_path.name}",
        "category": "MuM's",
    }


def _parse_mums_agent_block(block: str) -> Optional[Dict[str, Any]]:
    """Parse a single agent section from a MuM's crew file."""
    # Extract agent name from heading
    name_m = re.match(r"^### `([^`]+)`", block.strip())
    if not name_m:
        return None
    name = name_m.group(1).strip()

    body = block

    # Agent ID
    agent_id_m = re.search(r"\*\*Agent ID:\*\*\s*`([^`]+)`", body)
    agent_id = agent_id_m.group(1) if agent_id_m else None

    # Role
    role_m = re.search(r"\*\*Role:\*\*\s*`?(\w+)`?", body)
    role = role_m.group(1) if role_m else "worker"

    # Model tier
    tier_m = re.search(r"\*\*Model tier:\*\*\s*`?(\w+)`?", body)
    model_tier = tier_m.group(1) if tier_m else None

    # Goal
    goal_m = re.search(
        r"\*\*Goal:\*\*\s*\n((?:  .+?\n)+)",
        body,
        re.MULTILINE,
    )
    goal = goal_m.group(1).strip() if goal_m else ""

    # Backstory
    bs_m = re.search(
        r"\*\*Backstory:\*\*\s*\n((?:  .+?\n)+)",
        body,
        re.MULTILINE,
    )
    backstory = bs_m.group(1).strip() if bs_m else ""

    # Knowledge bases
    kb_block_m = re.search(
        r"\*\*Knowledge bases:\*\*\s*\n((?:\s*-\s*`?\w+_kb`?\s*\n)+)",
        body,
    )
    knowledge_sources = []
    if kb_block_m:
        knowledge_sources = re.findall(r"`?(\w+_kb)`?", kb_block_m.group(1))

    return {
        "name": name,
        "role": role,
        "goal": goal,
        "backstory": backstory,
        "knowledge_sources": knowledge_sources,
        "model_tier": model_tier,
        "mums_agent_id": agent_id,
        "tools": [],  # resolved at runtime via bundles
        "verbose": 2,
    }


def _parse_mums_default_tasks(content: str) -> List[Dict[str, str]]:
    """Parse ### `task_id`\\ndesc blocks anywhere in the content.

    These are the per-crew default tasks that all agents share, plus
    per-agent tasks under **Default tasks:** sections.
    """
    tasks = []
    # Match ### `task_id`\ndesc — desc is on the next non-empty line
    for m in re.finditer(
        r"### `([^`]+)`\s*\n+([^\n#]+)",
        content,
    ):
        tid = m.group(1).strip()
        desc = m.group(2).strip()
        if tid and desc:
            tasks.append({"name": tid, "description": desc})
    return tasks


# ============================================================================
# Patch: extend seed_builtin_templates to handle MuM's format
# ============================================================================

def apply(seed_builtin_templates_module) -> None:
    """Monkey-patch seed_builtin_templates to add MuM's support.

    This adds:
      - parse_mums_crew_file function
      - MuM's crew file detection (filename pattern: <slug>_crew.md,
        NOT in v1 list)
      - New source directory: assets/megalodon/crews-new/
    """
    # Add the new parser function
    seed_builtin_templates_module.parse_mums_crew_file = parse_mums_crew_file

    # Patch parse_markdown_template to try MuM's first if filename matches
    original_parse = seed_builtin_templates_module.parse_markdown_template

    def patched_parse(md_path: Path) -> Optional[Dict[str, Any]]:
        # Detect MuM's format: file has "(MuM's)" or "Crew ID: MUMS-C-"
        try:
            content_sample = md_path.read_text(encoding="utf-8")[:500]
            is_mums = (
                "(MuM's)" in content_sample
                or "Crew ID: `MUMS-C-" in content_sample
                or "mums_crew_id" in content_sample
            )
        except Exception:
            is_mums = False
        if is_mums:
            result = parse_mums_crew_file(md_path)
            if result:
                return result
        return original_parse(md_path)

    seed_builtin_templates_module.parse_markdown_template = patched_parse

    # Patch the default crew directories to include MuM's location
    # The main() function usually reads from one or two source dirs
    # We add a new source: assets/megalodon/crews-new/
    original_main = seed_builtin_templates_module.main

    def patched_main() -> None:
        """Extended main that also scans assets/megalodon/crews-new/."""
        # Find project root
        # /ShizoAI-Studio/workspace/user0/o0rb.code/addons/...
        cwd = Path(os.getcwd())
        # Try multiple search paths
        candidates = [
            Path("/ShizoAI-Studio/workspace/user0/o0rb.code/addons/agent/shizoai-react/assets/crews-new"),
            cwd / "addons" / "agent" / "shizoai-react" / "assets" / "crews-new",
            cwd.parent / "addons" / "agent" / "shizoai-react" / "assets" / "crews-new",
        ]
        mums_dir = None
        for c in candidates:
            if c.exists():
                mums_dir = c
                break

        if mums_dir and mums_dir.exists():
            logger.info(f"🔧 MuM's importer patch active — scanning {mums_dir}")
            engine = seed_builtin_templates_module.get_engine()
            count = 0
            for md_path in sorted(mums_dir.glob("*_crew.md")):
                if md_path.stem.endswith("_crew_crew"):
                    continue
                template = parse_mums_crew_file(md_path)
                if template:
                    try:
                        seed_builtin_templates_module.seed_template_to_db(template, engine)
                        count += 1
                    except Exception as e:
                        logger.error(f"  ❌ Failed to seed {md_path.name}: {e}")
            logger.info(f"✅ MuM's patch seeded {count} crew templates")
        else:
            logger.info("⏭️  MuM's importer patch: crews-new/ not found, skipping")

        # Call original main
        original_main()

    seed_builtin_templates_module.main = patched_main

    logger.info("✅ MuM's importer patch applied to seed_builtin_templates")


# ============================================================================
# Drop-in replacement
# ============================================================================

def main() -> None:
    """Standalone main for the patched importer.

    Run as:
        python3 MUMS_SHIZOAI_IMPORTER_PATCH.py
    """
    # Try to import seed_builtin_templates and apply
    try:
        import sys
        # Add the original module path
        sys.path.insert(0, "/ShizoAI-Studio/api")
        import seed_builtin_templates
        apply(seed_builtin_templates)
        seed_builtin_templates.main()
    except ImportError as e:
        logger.error(f"Could not import seed_builtin_templates: {e}")
        # Fall back to running just the MuM's loader
        from sqlalchemy import create_engine
        import os

        cwd = Path(os.getcwd())
        candidates = [
            Path("/ShizoAI-Studio/workspace/user0/o0rb.code/addons/agent/shizoai-react/assets/crews-new"),
            cwd / "addons" / "agent" / "shizoai-react" / "assets" / "crews-new",
            cwd.parent / "addons" / "agent" / "shizoai-react" / "assets" / "crews-new",
        ]
        mums_dir = None
        for c in candidates:
            if c.exists():
                mums_dir = c
                break

        if not mums_dir:
            logger.error("No crews-new/ directory found")
            return

        # Stub: just print what would be parsed
        logger.info(f"📂 Found {mums_dir}")
        for md_path in sorted(mums_dir.glob("*_crew.md")):
            template = parse_mums_crew_file(md_path)
            if template:
                logger.info(
                    f"  ✓ {md_path.name}: {len(template['agents'])} agents, "
                    f"{len(template.get('knowledge_sources', []))} KBs, "
                    f"{len(template.get('bundles', []))} bundles, "
                    f"{len(template.get('tasks', []))} tasks"
                )


if __name__ == "__main__":
    main()