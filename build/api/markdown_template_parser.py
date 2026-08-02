#!/usr/bin/env python3
"""
Unified Markdown Crew/Template Parser
=====================================

Single source of truth for parsing crew templates from markdown. Used by
both the auto-importer (seed_builtin_templates.py) and the UI import
endpoint (/api/templates/import_markdown).

Supports two schemas (auto-detected per file):

Schema A (legacy / Helge v1 — assets/crews/*.md at top level):
    # Crew Display Name
    **Crew Goal:** <one-liner>
    ### Agent Name
    - **Role:** <role>
    - **Goal:** <goal>
    - **Backstory:** <text>
    - **Tools:** tool1, tool2
    - **verbose:** 2
    ### `task_id` <description>

Schema B (MuM's v2 — assets/crews/mums/*.md and UI uploads):
    # Crew Display Name (suffix)
    > Crew ID: `MUMS-C-F-09`
    > Bundles: `B05_memory_read`, `B06_memory_write`
    > Agent count: 9
    > KBs: `kbid1`, `kbid2`
    ### `AgentName`
    **Agent ID:** `MUMS-A-F-09-01`
    **Role:** `owner`
    **Model tier:** `standard`
    **Knowledge bases:**
    - `kbid1`
    - `kbid2`
    **Goal:** <goal text>
    **Backstory:** <backstory text>
    **Tools:**
    - `tool1`
    - `tool2`
    ### `task_id` <description>

Both schemas are emitted as the same dict shape (see parse_markdown_template
in seed_builtin_templates.py) so downstream code is uniform.

Usage
-----
    from markdown_template_parser import parse_crew_markdown

    tmpl = parse_crew_markdown(md_text, fallback_name="unnamed",
                                source_label="ui:upload",
                                category="uncategorized")
    if tmpl:
        # tmpl has: name, description, goal, agents, tasks, source, category
        ...
"""
from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Tuple

# ── Emoji / display-name cleanup ────────────────────────────────────────────
_EMOJI_RE = re.compile(
    r'[\U0001F300-\U0001FAFF\U0001F600-\U0001F64F\U0001F680-\U0001F6FF'
    r'\U0001F900-\U0001F9FF\u2600-\u26FF\u2700-\u27BF\u2B50\u2934\u2935'
    r'\u25AA\u25AB\u25FB\u25FC\u25FD\u25FE\u2B1B\u2B1C\u25FC\u25FB]',
    flags=re.UNICODE,
)


def _clean_name(raw: str) -> str:
    """Strip leading emoji from H1 names, fall back to ``raw``."""
    cleaned = _EMOJI_RE.sub('', raw).strip()
    return cleaned or raw


# ── Helpers for both schemas ────────────────────────────────────────────────

def _parse_inline_bullet_list(body: str, key: str) -> List[str]:
    """Parse `- **Key:** value1, value2` or `- value1\n- value2` style lists."""
    # Variant 1: - **Key:** v1, v2 (comma-separated)
    m = re.search(rf'-\s+\*\*{re.escape(key)}\s*:\*\*\s*(.+?)(?=\n\s*-|\n\s*$|\Z)',
                  body, re.DOTALL)
    if m:
        return [t.strip() for t in m.group(1).split(",") if t.strip()]
    # Variant 2: - v1\n- v2 (just a list under a key header)
    m = re.search(rf'\*\*{re.escape(key)}\s*:\*\*\s*\n((?:\s*-\s+.+\n?)+)', body)
    if m:
        return [t.strip() for t in re.findall(r'-\s+`?([^`\n]+)`?', m.group(1)) if t.strip()]
    return []


def _parse_inline_field(body: str, key: str) -> str:
    """Parse `**Key:** value` (single-line)."""
    m = re.search(rf'\*\*{re.escape(key)}\s*:\*\*\s*(.+?)(?=\n\s*\*\*[A-Z]|\Z)',
                  body, re.DOTALL)
    if m:
        return m.group(1).strip()
    return ""


def _yf(y: str, f: str) -> str:
    """YAML field extractor: `^field: value` (multiline-safe)."""
    m = re.search(rf'^{f}\s*:\s*(.+?)(?=\n\S|\Z)', y, re.MULTILINE | re.DOTALL)
    return m.group(1).strip() if m else ""


def _yl(y: str, f: str) -> list:
    """YAML list extractor: `^field:\\n  - item\\n  - item`."""
    m = re.search(rf'^{f}\s*:\s*\n((?:\s+-\s+.+\n?)*)', y, re.MULTILINE)
    if not m:
        return []
    return [i.strip() for i in re.findall(r'\s+-\s+(.+)', m.group(1)) if i.strip()]


def _cv(v: str) -> str:
    """Clean value: strip `>` blockquote markers, normalize whitespace, drop quotes."""
    if not v:
        return ""
    v = re.sub(r'^>\s*\n?', '', v, flags=re.MULTILINE)
    return re.sub(r'\s+', ' ', v.strip().strip('"').strip("'")).strip()


def _parse_blockquote_field(content: str, key: str) -> str:
    """Parse `> Key: value` blockquote-style metadata (Schema B crew-level)."""
    for line in content.splitlines():
        m = re.match(rf'>\s*{re.escape(key)}\s*:\s*(.+)', line)
        if m:
            return m.group(1).strip()
    return ""


# ── Agent extraction (Schema A: bullet-list) ────────────────────────────────

def _parse_agents_schema_a(content: str) -> List[Dict[str, Any]]:
    """Schema A agents: `### Agent Name` followed by `- **Field:**` lines.

    Also handles the legacy YAML-fenced variant where the agent block is:
        ### Agent Name
        ```yaml
        role: ...
        goal: ...
        ```
    Both sub-formats are detected and merged.
    """
    agents = []
    # ── Pass 1: bullet-list agents ──
    secs = re.split(r'^###\s+(?!`)(.+)$', content, flags=re.MULTILINE)
    for i in range(1, len(secs), 2):
        name = secs[i].strip()
        body = secs[i + 1] if i + 1 < len(secs) else ""
        # If body has a YAML block, parse that
        yaml_m = re.search(r'```yaml\s*\n(.*?)```', body, re.DOTALL)
        if yaml_m:
            y = yaml_m.group(1)
            role = _yf(y, "role")
            goal = _cv(_yf(y, "goal"))
            back = _cv(_yf(y, "backstory"))
            v = _yf(y, "verbose")
            tools = _yl(y, "tools")
        else:
            role = _parse_inline_field(body, "Role")
            goal = _parse_inline_field(body, "Goal")
            back = _parse_inline_field(body, "Backstory")
            v = _parse_inline_field(body, "verbose")
            tools = _parse_inline_bullet_list(body, "Tools")
        if not role:
            continue
        agents.append({
            "name": name,
            "role": role,
            "goal": goal or f"Als {role} arbeite ich im Team.",
            "backstory": back or "",
            "tools": tools,
            "verbose": int(v) if v.isdigit() else 2,
        })
    return agents


# ── Agent extraction (Schema B: code-fenced AgentID) ─────────────────────────

def _parse_agents_schema_b(content: str) -> List[Dict[str, Any]]:
    r"""Schema B agents: `### `AgentName`` followed by `**Field:**` lines."""
    agents = []
    pattern = re.compile(
        r'^###\s+`(?P<name>[^`]+)`\s*\n'
        r'(?P<body>.*?)(?=^###\s+`|\Z)',
        re.MULTILINE | re.DOTALL,
    )
    for m in pattern.finditer(content):
        name = m.group("name").strip()
        body = m.group("body")
        agent_id = _parse_inline_field(body, "Agent ID")
        role = _parse_inline_field(body, "Role").strip("`")
        model_tier = _parse_inline_field(body, "Model tier").strip("`")
        goal = _parse_inline_field(body, "Goal")
        back = _parse_inline_field(body, "Backstory")
        kbs = _parse_inline_bullet_list(body, "Knowledge bases")
        tools = _parse_inline_bullet_list(body, "Tools")
        if not role:
            continue
        # Schema B doesn't have a "verbose" — derive from model_tier
        verbose = {"light": 0, "standard": 1, "heavy": 2}.get(model_tier, 2)
        agents.append({
            "name": name,
            "role": role or name,
            "goal": goal or f"Als {role} arbeite ich im Team.",
            "backstory": back or "",
            "tools": tools,
            "knowledge_sources": kbs,
            "agent_id": agent_id.strip("`") if agent_id else "",
            "model_tier": model_tier,
            "verbose": verbose,
        })
    return agents


# ── Task extraction (both schemas) ──────────────────────────────────────────

def _parse_tasks(content: str) -> List[Dict[str, str]]:
    r"""Parse `### `task_id` <description>` (or `### task_id` for legacy)."""
    tasks: List[Dict[str, str]] = []
    for block in re.finditer(
        r'###\s+`?(?P<task_id>[^`\n]+)`?\s*\n?(?P<task_desc>[^\n]*)',
        content,
    ):
        tid = block.group("task_id").strip().strip("`")
        tdesc = block.group("task_desc").strip()
        if tid and not _looks_like_agent(tid):
            tasks.append({"name": tid, "description": tdesc})
    return tasks


def _looks_like_agent(name: str) -> bool:
    """Heuristic: Schema B task IDs are lowercase_snake_case, agent names are
    PascalCase or contain backticks. Filter out agent headings accidentally
    matched as tasks."""
    if "`" in name:
        return True
    if re.match(r'^[A-Z][A-Za-z0-9_]+$', name):
        return True
    return False


# ── Crew-level metadata extraction (Schema B) ──────────────────────────────

def _parse_crew_metadata_schema_b(content: str) -> Dict[str, str]:
    """Parse the `> Key: value` blockquote block at the top of a Schema B file."""
    md: Dict[str, str] = {}
    for line in content.splitlines():
        m = re.match(r'>\s*([A-Za-z][A-Za-z _]+):\s*(.+)', line)
        if m:
            key = m.group(1).strip().lower().replace(" ", "_")
            md[key] = m.group(2).strip()
        elif line.strip().startswith(">") and md:
            # continuation of previous blockquote value
            pass
        elif not line.strip().startswith(">"):
            if md:
                break  # blockquote block ended
    return md


# ── Public API ─────────────────────────────────────────────────────────────

def parse_crew_markdown(
    md_text: str,
    fallback_name: str = "Untitled Crew",
    source_label: str = "md:unknown",
    category: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    """Parse any supported markdown crew template.

    Auto-detects schema (A vs B) per file. Returns None if no agents found.
    See module docstring for the two supported schemas.

    Args:
        md_text:       raw markdown text
        fallback_name: used when no H1 heading is present
        source_label:  human-readable source tag (e.g. "md:foo.md" or "ui:upload")
        category:      category override; if None, defaults to "uncategorized"

    Returns the same dict shape used by both the auto-importer and the UI
    import endpoint, so downstream code is uniform:

        {
            "name": str, "description": str, "goal": str,
            "agents": [ {"name", "role", "goal", "backstory",
                         "tools", "verbose", ...}, ... ],
            "tasks": [ {"name", "description"}, ... ],
            "source": str, "category": str,
        }
    """
    content = md_text
    # ── Detect schema by H1 and content fingerprint ──
    h1_match = re.search(r'^#\s+(.+)', content, re.MULTILINE)
    crew_name_raw = h1_match.group(1).strip() if h1_match else fallback_name
    crew_name = _clean_name(crew_name_raw) or fallback_name

    # Schema B fingerprint: at least one `> Crew ID:` line OR one
    # `### \`PascalCase\`` heading with `**Agent ID:**` body
    is_schema_b = bool(
        re.search(r'^>\s*Crew ID\s*:', content, re.MULTILINE) or
        re.search(r'###\s+`[^`]+`\s*\n\s*\*\*Agent ID\*\*', content)
    )

    if is_schema_b:
        # Crew-level blockquote metadata
        meta = _parse_crew_metadata_schema_b(content)
        crew_goal = _parse_blockquote_field(content, "Goal") or _parse_blockquote_field(content, "Crew Goal")
        if not crew_goal:
            # Fall back to the first paragraph after the blockquote
            after_bq = re.split(r'^---\s*$', content, maxsplit=1, flags=re.MULTILINE)
            if len(after_bq) > 1:
                first_para = re.search(r'^(?!\s*###)(.+)$', after_bq[1], re.MULTILINE)
                if first_para:
                    crew_goal = first_para.group(1).strip()

        agents = _parse_agents_schema_b(content)
        source = f"{source_label} [B]"
    else:
        # Schema A: **Crew Goal:** one-liner at the top
        goal_match = re.search(r'\*\*Crew Goal:\*\*\s*(.+)', content)
        crew_goal = goal_match.group(1).strip() if goal_match else ""
        agents = _parse_agents_schema_a(content)
        source = f"{source_label} [A]"

    if not agents:
        return None

    tasks = _parse_tasks(content)

    result: Dict[str, Any] = {
        "name": crew_name,
        "description": crew_goal,
        "goal": crew_goal,
        "agents": agents,
        "tasks": tasks,
        "source": source,
        "category": category or "uncategorized",
    }
    return result


def parse_crew_markdown_file(
    md_path,
    category: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    """Convenience wrapper for Path-like inputs."""
    from pathlib import Path
    p = Path(md_path)
    try:
        text = p.read_text(encoding="utf-8")
    except Exception:
        return None
    return parse_crew_markdown(
        md_text=text,
        fallback_name=p.stem.replace("_", " ").title(),
        source_label=f"md:{p.name}",
        category=category,
    )