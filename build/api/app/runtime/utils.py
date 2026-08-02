"""Runtime utility helpers for ShizoAI — runtime port.

Originally: build/shared/utils.py
Stripped:
  - ``from streamlit import markdown`` (used by ``fix_columns_width``)
  - the entire ``fix_columns_width()`` function (UI-only CSS injection)
  - ``ss.*`` patterns: not present in the original utils.py

Also provides a thin ``db_utils`` adapter over the new
``app.db.operations`` generic entity store so the legacy
``save_crew(crew)`` / ``load_crews()`` style calls used by
``my_crew.py`` / ``my_agent.py`` / ``my_task.py`` /
``my_knowledge_source.py`` keep working without rewriting them.
"""
import random
import string
import markdown as md
from datetime import datetime
import re
from crewai import TaskOutput

# Re-export rnd_id from db.operations so callers in this package
# can use a single import. The OLD `rnd_id(8)` from utils.py used
# string.ascii_letters+digits; the NEW one uses a no-ambiguous alphabet
# of 6 chars by default. We keep the OLD 8-char length to preserve
# existing ID format on disk.
from app.db.operations import rnd_id as _rnd_id_new  # noqa: F401


def rnd_id(length: int = 8) -> str:
    """Random alphanumeric ID. Uses the legacy full alphabet (default length 8)
    so existing entity IDs in the database keep working.
    """
    characters = string.ascii_letters + string.digits
    return "".join(random.choice(characters) for _ in range(length))


def escape_quotes(s: str) -> str:
    return s.replace('"', '\\"').replace("'", "\\'")


def fix_columns_width():
    """Removed in the runtime port — this only injected CSS into a
    Streamlit page. The function is kept as a stub that raises so any
    accidental call surfaces immediately.
    """
    raise NotImplementedError(
        "fix_columns_width() is a Streamlit-only CSS helper and was "
        "stripped from the runtime port."
    )


def generate_printable_view(crew_name, result, inputs, formatted_result, created_at=None):
    """
    Generates a simple HTML view for printing.
    """
    if created_at is None:
        created_at = datetime.now().isoformat()
    created_at_str = datetime.fromisoformat(created_at).strftime('%Y-%m-%d %H:%M:%S')

    fixed_md = normalize_list_indentation(formatted_result)

    # Convert Markdown -> HTML
    markdown_html = md.markdown(
        fixed_md,
        extensions=['markdown.extensions.extra']
    )

    html_content = f"""
    <html>
        <head>
            <title>ShizoAI result - {crew_name}</title>
            <style>
                body {{
                    font-family: 'Arial', sans-serif;
                    padding: 20px;
                    max-width: 800px;
                    margin: auto;
                }}
                h1 {{
                    color: #f05252;
                }}
                .section {{
                    margin: 20px 0;
                }}
                .input-item {{
                    margin: 5px 0;
                }}
                h2, h3, h4, h5, h6 {{
                    color: #333;
                    margin-top: 1em;
                }}
                code {{
                    background-color: #f5f5f5;
                    padding: 2px 4px;
                    border-radius: 3px;
                    font-family: 'Consolas', 'Courier New', monospace;
                }}
                pre code {{
                    background-color: #f5f5f5;
                    display: block;
                    padding: 10px;
                    white-space: pre-wrap;
                    font-family: 'Consolas', 'Courier New', monospace;
                }}
                @media print {{
                    #printButton {{
                        display: none;
                    }}
                    .page-break {{
                        page-break-before: always;
                    }}
                    body {{
                        -webkit-print-color-adjust: exact;
                        print-color-adjust: exact;
                    }}
                }}
            </style>
        </head>
        <body>
            <button id="printButton" onclick="window.print();" style="margin-bottom: 20px;">
                Print
            </button>

            <h1>ShizoAI result</h1>
            <div class="section">
                <h2>Crew Information</h2>
                <p><strong>Crew Name:</strong> {crew_name}</p>
                <p><strong>Created:</strong> {created_at_str}</p>
            </div>
            <div class="section">
                <h2>Inputs</h2>
                {''.join(f'<div class="input-item"><strong>{k}:</strong><br><pre>{v}</pre></div>' for k, v in inputs.items())}
            </div>
            <div class="page-break"></div>
            <div class="section">
                {markdown_html}
            </div>
        </body>
    </html>
    """
    return html_content


def format_result(result):
    """
    Returns the result in a string format, extracting relevant data from nested structures if needed.
    """
    if isinstance(result, dict):
        if 'result' in result:
            if isinstance(result['result'], dict):
                if 'final_output' in result['result']:
                    return result['result']['final_output']
                elif 'raw' in result['result']:
                    return result['result']['raw']
                else:
                    return str(result['result'])
            elif hasattr(result['result'], 'raw'):
                return result['result'].raw
        return str(result)
    return str(result)


def normalize_list_indentation(md_text: str) -> str:
    """
    Converts lines starting with multiples of 2 spaces (AI-generated) into
    multiples of 4 spaces so Python-Markdown sees nested lists correctly.
    Preserves both '-' and '*' bullets.
    """
    normalized_lines = []
    for line in md_text.splitlines():
        # match lines with leading spaces, then '*' or '-' bullet
        m = re.match(r'^(?P<spaces> +)(?P<bullet>[-*])\s+(.*)$', line)
        if m:
            spaces = len(m.group('spaces'))
            level = spaces // 2  # AI indent levels (2 spaces each)
            new_indent = ' ' * (level * 4)
            bullet = m.group('bullet')
            content = m.group(3)
            normalized_lines.append(f"{new_indent}{bullet} {content}")
        else:
            normalized_lines.append(line)
    return "\n".join(normalized_lines)


def get_tasks_outputs_str(tasks_output: list, tasks: list = None):
    """Return a formatted string of task outputs, optionally including task descriptions."""
    strRes = ""
    for idx, task_output in enumerate(tasks_output):
        val = task_output.raw if isinstance(task_output, TaskOutput) else task_output
        desc = ""
        if tasks and idx < len(tasks):
            task = tasks[idx]
            desc = getattr(task, "description", str(task))
        title = f"#  {desc}" if desc else "#  TASK"
        strRes += f"\n\n{title}\n{val}\n\n==========\n"
    return strRes


# ═══════════════════════════════════════════════════════════════════════
# db_utils ADAPTER
# ═══════════════════════════════════════════════════════════════════════
# The OLD `db_utils` module exposed entity-specific save/load helpers
# (save_crew, load_crews, save_agent, …). The NEW
# `app.db.operations` exposes a generic ``save_entity(entity_type, id, data)``
# / ``load_entities(entity_type)`` API. This adapter preserves the
# legacy call-sites so the runtime port does not have to rewrite
# MyCrew / MyAgent / MyTask / MyKnowledgeSource.
# ═══════════════════════════════════════════════════════════════════════
from app.db import operations as _ops


def _entity_to_dict(obj) -> dict:
    """Best-effort dict serialisation used by the save_* helpers."""
    if isinstance(obj, dict):
        return obj
    if hasattr(obj, "__dict__"):
        return {k: v for k, v in obj.__dict__.items() if not k.startswith("_")}
    return {"value": str(obj)}


def save_crew(crew) -> None:
    """Persist a crew (MyCrew or dict) to the generic entity store."""
    data = _entity_to_dict(crew)
    # Drop runtime-only fields that don't belong in the DB
    data.pop("edit_key", None)
    data.pop("tasks_order_key", None)
    _ops.save_entity("crew", crew.id if hasattr(crew, "id") else data.get("id", ""), data)


def load_crews() -> list:
    """Load crews as plain dicts. The runtime port does not reconstruct
    MyCrew instances here — callers that need MyCrew objects should
    rehydrate them via MyCrew(**data) themselves."""
    return [
        {"id": row["id"], **row["data"]}
        for row in _ops.load_entities("crew")
    ]


def delete_crew(crew_id) -> bool:
    return _ops.delete_entity("crew", crew_id)


def save_agent(agent) -> None:
    data = _entity_to_dict(agent)
    data.pop("edit_key", None)
    _ops.save_entity("agent", agent.id if hasattr(agent, "id") else data.get("id", ""), data)


def load_agents() -> list:
    return [
        {"id": row["id"], **row["data"]}
        for row in _ops.load_entities("agent")
    ]


def delete_agent(agent_id) -> bool:
    return _ops.delete_entity("agent", agent_id)


def save_task(task) -> None:
    data = _entity_to_dict(task)
    data.pop("edit_key", None)
    # If the task has an agent object, store only its id
    if "agent" in data and data["agent"] is not None and hasattr(data["agent"], "id"):
        data["agent_id"] = data["agent"].id
        data.pop("agent", None)
    _ops.save_entity("task", task.id if hasattr(task, "id") else data.get("id", ""), data)


def load_tasks() -> list:
    out = []
    for row in _ops.load_entities("task"):
        d = row["data"]
        if "agent" not in d and "agent_id" in d:
            d["agent_id"] = d["agent_id"]
        out.append({"id": row["id"], **d})
    return out


def delete_task(task_id) -> bool:
    return _ops.delete_entity("task", task_id)


def save_knowledge_source(ks) -> None:
    data = _entity_to_dict(ks)
    data.pop("edit_key", None)
    _ops.save_entity("knowledge_source", ks.id if hasattr(ks, "id") else data.get("id", ""), data)


def load_knowledge_sources() -> list:
    return [
        {"id": row["id"], **row["data"]}
        for row in _ops.load_entities("knowledge_source")
    ]


def delete_knowledge_source(ks_id) -> bool:
    return _ops.delete_entity("knowledge_source", ks_id)
