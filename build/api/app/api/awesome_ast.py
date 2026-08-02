"""AST-Parser for awesome-resources CrewAI Python definitions.

The legacy awesome_templates parser only reads markdown with a fixed
`# Title` / `**Crew Goal:**` / `### Agent` schema. The actual repos cloned
from GitHub (`crewAI-examples`, `marketplace-crew-template`,
`Awesome-AI-Agents-HUB-for-CrewAI`) are real CrewAI projects with `agents.py`
and `tasks.py` Python modules. This module walks the AST and extracts:

  * `Agent(role=..., goal=..., backstory=..., verbose=..., allow_delegation=...)`
  * `Task(description=..., expected_output=..., agent=...)`

and synthesises a `crew_templates` row compatible with our schema.
"""
from __future__ import annotations

import ast
import logging
import re
from pathlib import Path
from typing import Optional

logger = logging.getLogger("shizoai.api.awesome_ast")


# ── Keyword helpers ──────────────────────────────────────────────────────────

def _kw(call: ast.Call, key: str) -> Optional[ast.AST]:
    """Return the AST node for a keyword argument (None if missing)."""
    for kw in call.keywords:
        if kw.arg == key:
            return kw.value
    return None


def _literal_str(node):
    """Resolve a possibly-fstring AST node to a plain string."""
    if node is None:
        return ""
    try:
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            return node.value
        if isinstance(node, ast.JoinedStr):
            parts = []
            for v in node.values:
                if isinstance(v, ast.Constant) and isinstance(v.value, str):
                    parts.append(v.value)
                else:
                    parts.append("{...}")
            return "".join(parts)
    except Exception:
        return ""
    return ""


def _literal_bool(node, default=False):
    if node is None:
        return default
    if isinstance(node, ast.Constant) and isinstance(node.value, bool):
        return node.value
    return default


def _is_agent_call(call):
    f = call.func
    if isinstance(f, ast.Name) and f.id == "Agent":
        return True
    if isinstance(f, ast.Attribute) and f.attr == "Agent":
        return True
    return False


def _is_task_call(call):
    f = call.func
    if isinstance(f, ast.Name) and f.id == "Task":
        return True
    if isinstance(f, ast.Attribute) and f.attr == "Task":
        return True
    return False


# ── File parsers ─────────────────────────────────────────────────────────────

def parse_agents_file(path):
    """Return one dict per `Agent(...)` call inside `path`."""
    try:
        src = path.read_text(encoding="utf-8", errors="ignore")
        tree = ast.parse(src)
    except Exception as e:
        logger.warning("parse_agents_file: %s failed: %s", path, e)
        return []

    agents = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        if not _is_agent_call(node):
            continue
        agents.append({
            "name": "",
            "role": _literal_str(_kw(node, "role")),
            "goal": _literal_str(_kw(node, "goal")),
            "backstory": _literal_str(_kw(node, "backstory")),
            "verbose": _literal_bool(_kw(node, "verbose"), default=False),
            "allow_delegation": _literal_bool(_kw(node, "allow_delegation"), default=False),
        })
    return agents


def parse_tasks_file(path):
    """Return one dict per `Task(...)` call inside `path`."""
    try:
        src = path.read_text(encoding="utf-8", errors="ignore")
        tree = ast.parse(src)
    except Exception as e:
        logger.warning("parse_tasks_file: %s failed: %s", path, e)
        return []

    tasks = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        if not _is_task_call(node):
            continue
        tasks.append({
            "description": _literal_str(_kw(node, "description")),
            "expected_output": _literal_str(_kw(node, "expected_output")),
        })
    return tasks


def _readme_title(crew_dir):
    """Read first H1 / heading from README.md -> human title."""
    for name in ("README.md", "readme.md", "Readme.md"):
        p = crew_dir / name
        if p.is_file():
            try:
                txt = p.read_text(encoding="utf-8", errors="ignore")
            except Exception:
                continue
            for line in txt.splitlines():
                m = re.match(r"^\s*#\s+(.+)", line)
                if m:
                    return m.group(1).strip().lstrip("\U0001F300-\U0001FAFF\u2600-\u27BF").strip()
                stripped = line.strip()
                if stripped and not stripped.startswith(("#", "!", "[", "<", "---")):
                    return stripped
            break
    return crew_dir.name.replace("_", " ").replace("-", " ").title()


# ── Top-level discovery ─────────────────────────────────────────────────────

AGENTS_FILENAMES = {"agents.py", "agent.py"}
TASKS_FILENAMES = {"tasks.py", "task.py"}
CREW_FILENAMES = {"crew.py", "main.py", "run.py"}




# YAML-based crews (CrewAI v2 project layout):
#   * `crew.py` declares a `@CrewBase` class
#   * `config/agents.yaml` + `config/tasks.yaml` hold the actual data
YAML_AGENTS_PATHS = ("config/agents.yaml", "agents.yaml", "config/agents.yml")
YAML_TASKS_PATHS  = ("config/tasks.yaml",  "tasks.yaml",  "config/tasks.yml")


def _has_crewbase_class(path):
    """True if path contains a `@CrewBase` decorated class (CrewAI v2 project)."""
    try:
        src = path.read_text(encoding="utf-8", errors="ignore")
        tree = ast.parse(src)
    except Exception:
        return False
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            for dec in node.decorator_list:
                if (isinstance(dec, ast.Name) and dec.id == "CrewBase") or \
                   (isinstance(dec, ast.Attribute) and dec.attr == "CrewBase"):
                    return True
    return False


def _collect_yaml_paths(crew_dir):
    """Return (agents_yaml_path, tasks_yaml_path, crew_py_path) for a directory
    using the CrewAI v2 YAML layout, or (None, None, None) if not applicable."""
    crew_py = None
    for name in ("crew.py", "main.py", "run.py"):
        p = crew_dir / name
        if p.is_file() and _has_crewbase_class(p):
            crew_py = p
            break
    if crew_py is None:
        return (None, None, None)
    agents_yaml = None
    tasks_yaml = None
    for rel in YAML_AGENTS_PATHS:
        p = crew_dir / rel
        if p.is_file():
            agents_yaml = p
            break
    for rel in YAML_TASKS_PATHS:
        p = crew_dir / rel
        if p.is_file():
            tasks_yaml = p
            break
    return (agents_yaml, tasks_yaml, crew_py)


def _parse_yaml_crew(crew_dir):
    """Parse a CrewAI v2 YAML-layout crew (config/agents.yaml + config/tasks.yaml).
    Returns the same dict shape as discover_crew_definitions entries."""
    agents_yaml, tasks_yaml, crew_py = _collect_yaml_paths(crew_dir)
    if not agents_yaml or not tasks_yaml:
        return None
    # Lazy-import yaml (PyYAML is in the runtime image, but stay defensive)
    try:
        import yaml  # type: ignore
    except Exception:
        logger.warning("PyYAML not available — cannot parse YAML crews in %s", crew_dir)
        return None
    try:
        agents_raw = yaml.safe_load(agents_yaml.read_text(encoding="utf-8", errors="ignore")) or {}
    except Exception as e:
        logger.warning("Failed to parse %s: %s", agents_yaml, e)
        agents_raw = {}
    try:
        tasks_raw = yaml.safe_load(tasks_yaml.read_text(encoding="utf-8", errors="ignore")) or {}
    except Exception as e:
        logger.warning("Failed to parse %s: %s", tasks_yaml, e)
        tasks_raw = {}

    agents = []
    for name, cfg in (agents_raw or {}).items():
        if not isinstance(cfg, dict):
            continue
        agents.append({
            "name": str(name),
            "role": str(cfg.get("role", "")).strip(),
            "goal": str(cfg.get("goal", "")).strip(),
            "backstory": str(cfg.get("backstory", "")).strip(),
            "verbose": bool(cfg.get("verbose", False)),
            "allow_delegation": bool(cfg.get("allow_delegation", False)),
        })
    tasks = []
    for name, cfg in (tasks_raw or {}).items():
        if not isinstance(cfg, dict):
            continue
        tasks.append({
            "description": str(cfg.get("description", "")).strip(),
            "expected_output": str(cfg.get("expected_output", "")).strip(),
            "agent_name": str(cfg.get("agent", "")).strip() or None,
        })
    if not agents:
        return None
    rel = crew_dir.relative_to(crew_dir.parents[len(crew_dir.parts) - 2 - 0]).as_posix() if False else crew_dir.name
    return {
        "agents": agents,
            "tasks": tasks,
        "source_files": {
            "agents": str(agents_yaml.name),
            "tasks": str(tasks_yaml.name),
            "crew": str(crew_py.name) if crew_py else None,
        },
    }


def discover_yaml_crew_definitions(repo_dir):
    """Independent pass that looks for `@CrewBase` + sibling YAML pairs.

    CrewAI v2 projects use `crew.py` with a `@CrewBase` decorated class plus
    `config/agents.yaml` + `config/tasks.yaml`. The legacy Python-layout
    detection in `discover_crew_definitions` would skip these because there
    is no `agents.py`/`tasks.py` next to the `@CrewBase` class.
    """
    if not repo_dir.is_dir():
        return []
    seen = set()
    out = []
    for crew_py in repo_dir.rglob("crew.py"):
        if any(s in str(crew_py) for s in ("__pycache__", ".venv", "site-packages",
                                            "node_modules", "/tests/", "/test_", "/.git/")):
            continue
        if not _has_crewbase_class(crew_py):
            continue
        crew_dir = crew_py.parent
        # Try YAML configs first in crew_dir, then in crew_dir/config
        for search_dir in (crew_dir, crew_dir / "config"):
            agents_yaml, tasks_yaml, _ = _collect_yaml_paths(search_dir)
            if agents_yaml and tasks_yaml:
                yaml_crew = _parse_yaml_crew(crew_dir if search_dir == crew_dir else search_dir)
                # Actually parse from the found paths
                if yaml_crew and yaml_crew["agents"]:
                    d_resolved = crew_dir.resolve()
                    if d_resolved in seen:
                        break
                    seen.add(d_resolved)
                    title = _readme_title(crew_dir)
                    rel = crew_dir.relative_to(repo_dir).as_posix()
                    out.append({
                        "name": title,
                        "rel_path": rel,
                        "description": f"Awesome crewAI template imported from {repo_dir.name}/{rel}",
                        "agents": yaml_crew["agents"],
                        "tasks": yaml_crew["tasks"],
                        "source_files": yaml_crew["source_files"],
                    })
                    break
    return out


def discover_crew_definitions(repo_dir):
    """Walk a repo and yield one dict per *complete* crew definition found.

    A "crew definition" is a directory that contains at least agents.py AND
    tasks.py (the canonical CrewAI starter layout).
    """
    if not repo_dir.is_dir():
        return []

    seen_dirs = set()
    candidates = []

    for name in AGENTS_FILENAMES:
        for p in repo_dir.rglob(name):
            if any(s in str(p) for s in ("__pycache__", ".venv", "site-packages",
                                          "node_modules", "/tests/", "/test_", "/.git/")):
                continue
            seen_dirs.add(p.parent)
    for name in TASKS_FILENAMES:
        for p in repo_dir.rglob(name):
            if any(s in str(p) for s in ("__pycache__", ".venv", "site-packages",
                                          "node_modules", "/tests/", "/test_", "/.git/")):
                continue
            if p.parent in seen_dirs:
                candidates.append(p.parent)

    seen = set()
    out = []

    # Independent YAML-layout pass (CrewAI v2: crew.py + config/*.yaml)
    try:
        yaml_crews = discover_yaml_crew_definitions(repo_dir)
    except Exception as e:
        logger.warning("discover_yaml_crew_definitions failed: %s", e)
        yaml_crews = []
    for yc in yaml_crews:
        out.append(yc)
        d_resolved = (repo_dir / yc["rel_path"]).resolve()
        seen.add(d_resolved)

    for d in candidates:
        d_resolved = d.resolve()
        if d_resolved in seen:
            continue
        seen.add(d_resolved)
        agents_py = next((d / n for n in AGENTS_FILENAMES if (d / n).is_file()), None)
        tasks_py = next((d / n for n in TASKS_FILENAMES if (d / n).is_file()), None)
        crew_py = next((d / n for n in CREW_FILENAMES if (d / n).is_file()), None)
        if not agents_py or not tasks_py:
            # --- try YAML layout (CrewAI v2) ---
            yaml_crew = _parse_yaml_crew(d)
            if yaml_crew and yaml_crew["agents"]:
                title = _readme_title(d)
                rel = d.relative_to(repo_dir).as_posix()
                out.append({
                    "name": title,
                    "rel_path": rel,
                    "description": f"Awesome crewAI template imported from {repo_dir.name}/{rel}",
                    "agents": yaml_crew["agents"],
                    "tasks": yaml_crew["tasks"],
                    "source_files": yaml_crew["source_files"],
                })
                continue
            continue
        agents = parse_agents_file(agents_py)
        tasks = parse_tasks_file(tasks_py)
        if not agents:
            continue
        title = _readme_title(d)
        rel = d.relative_to(repo_dir).as_posix()
        out.append({
            "name": title,
            "rel_path": rel,
            "description": f"Awesome crewAI template imported from {repo_dir.name}/{rel}",
            "agents": agents,
            "tasks": tasks,
            "source_files": {
                "agents": agents_py.relative_to(repo_dir).as_posix() if agents_py else None,
                "tasks": tasks_py.relative_to(repo_dir).as_posix() if tasks_py else None,
                "crew": crew_py.relative_to(repo_dir).as_posix() if crew_py else None,
            },
        })
    return out
