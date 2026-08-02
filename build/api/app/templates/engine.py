"""Full ShizoAI template snapshot import/export helpers.

Templates are archives/snapshots, not just crew metadata. A template can contain:
- crew values
- agents with tools and knowledge refs
- tasks with agent assignment/context
- knowledge source definitions
- tool definitions/ids

The Streamlit UI stores live objects in the JSON `entities` table via db_utils.
The API also has relational tables, but UI-level import/export must be complete
and deterministic first; relational sync can be layered on top.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, Iterable, List, Optional, Tuple


def _now() -> str:
    return datetime.now().isoformat()


def _as_list(value: Any) -> list:
    if value is None:
        return []
    if isinstance(value, list):
        return value
    if isinstance(value, tuple):
        return list(value)
    return [value]


def _first(*values, default=None):
    for value in values:
        if value is not None and value != "":
            return value
    return default


def _tool_to_dict(tool: Any) -> Dict[str, Any]:
    params = {}
    try:
        params = tool.get_parameters()
    except Exception:
        params = getattr(tool, "parameters", {}) or {}
    return {
        "id": getattr(tool, "tool_id", None) or getattr(tool, "id", None),
        "tool_id": getattr(tool, "tool_id", None) or getattr(tool, "id", None),
        "name": getattr(tool, "name", None) or str(tool),
        "description": getattr(tool, "description", "") or "",
        "parameters": params,
        "is_active": getattr(tool, "_is_active", True),
    }


def _knowledge_to_dict(ks: Any) -> Dict[str, Any]:
    return {
        "id": getattr(ks, "id", None),
        "name": getattr(ks, "name", None),
        "source_type": getattr(ks, "source_type", "string"),
        "source_path": getattr(ks, "source_path", ""),
        "content": getattr(ks, "content", ""),
        "metadata": getattr(ks, "metadata", {}) or {},
        "chunk_size": getattr(ks, "chunk_size", 4000),
        "chunk_overlap": getattr(ks, "chunk_overlap", 200),
        "created_at": getattr(ks, "created_at", None) or _now(),
    }


def _agent_key(agent_def: Dict[str, Any]) -> str:
    return str(_first(agent_def.get("name"), agent_def.get("role"), default="Agent")).strip().lower()


def _task_key(task_def: Dict[str, Any]) -> str:
    return str(_first(task_def.get("name"), task_def.get("description"), default="Task")).strip().lower()


def _knowledge_key(ks_def: Dict[str, Any]) -> str:
    return str(_first(ks_def.get("name"), ks_def.get("id"), default="Knowledge Source")).strip().lower()


def _unique_name(base: str, existing: Iterable[str], sep: str = "_") -> str:
    existing_set = {str(x) for x in existing if x is not None}
    candidate = base
    idx = 1
    while candidate in existing_set:
        candidate = f"{base}{sep}{idx}"
        idx += 1
    return candidate


def normalize_template_payload(payload: Dict[str, Any], template_name: Optional[str] = None) -> Dict[str, Any]:
    """Return canonical full template snapshot.

    Accepts old `crew_data` shape and newer full snapshot shape. Keeps unknown keys.
    """
    if not isinstance(payload, dict):
        payload = {}
    crew_data = payload.get("crew_data") if isinstance(payload.get("crew_data"), dict) else payload
    name = _first(template_name, payload.get("name"), crew_data.get("name"), payload.get("template_name"), default="Imported Template")
    agents = _as_list(crew_data.get("agents"))
    tasks = _as_list(crew_data.get("tasks"))
    tools = _as_list(crew_data.get("tools"))
    knowledge = _as_list(_first(crew_data.get("knowledge_sources"), crew_data.get("knowledge"), default=[]))

    # Pull embedded tools/knowledge from agents into top-level collections too.
    tool_seen = {str(_first(t.get("tool_id") if isinstance(t, dict) else None, t.get("id") if isinstance(t, dict) else None, t.get("name") if isinstance(t, dict) else t)) for t in tools}
    knowledge_seen = {str(_first(k.get("id") if isinstance(k, dict) else None, k.get("name") if isinstance(k, dict) else k)) for k in knowledge}
    for agent in agents:
        if not isinstance(agent, dict):
            continue
        for tool in _as_list(agent.get("tools")):
            if isinstance(tool, dict):
                key = str(_first(tool.get("tool_id"), tool.get("id"), tool.get("name")))
                if key and key not in tool_seen:
                    tools.append(tool); tool_seen.add(key)
        for ks in _as_list(_first(agent.get("knowledge_sources"), agent.get("knowledge"), default=[])):
            if isinstance(ks, dict):
                key = str(_first(ks.get("id"), ks.get("name")))
                if key and key not in knowledge_seen:
                    knowledge.append(ks); knowledge_seen.add(key)

    return {
        **crew_data,
        "schema_version": 2,
        "name": name,
        "goal": _first(crew_data.get("goal"), payload.get("description"), default=""),
        "description": _first(payload.get("description"), crew_data.get("description"), crew_data.get("goal"), default=""),
        "agents": [a for a in agents if isinstance(a, dict)],
        "tasks": [t for t in tasks if isinstance(t, dict)],
        "tools": [t for t in tools if isinstance(t, dict) or isinstance(t, str)],
        "knowledge_sources": [k for k in knowledge if isinstance(k, dict)],
        "process": _first(crew_data.get("process"), default="Proceself._ss.sequential"),
        "verbose": _first(crew_data.get("verbose"), default=True),
        "memory": _first(crew_data.get("memory"), default=False),
        "cache": _first(crew_data.get("cache"), default=True),
        "planning": _first(crew_data.get("planning"), default=False),
        "planning_llm": crew_data.get("planning_llm"),
        "max_rpm": _first(crew_data.get("max_rpm"), default=1000),
        "manager_llm": crew_data.get("manager_llm"),
        "manager_agent_id": crew_data.get("manager_agent_id"),
        "source": _first(crew_data.get("source"), payload.get("source"), default=""),
    }


def build_template_snapshot_from_crew(crew: Any, all_tools=None, all_knowledge_sources=None) -> Dict[str, Any]:
    """Create a full template snapshot from a live MyCrew object."""
    all_tools = list(all_tools or [])
    tool_by_id = {getattr(t, "tool_id", None): t for t in all_tools}
    all_knowledge_sources = list(all_knowledge_sources or [])
    ks_by_id = {getattr(k, "id", None): k for k in all_knowledge_sources}

    agents = []
    tools = {}
    knowledge = {}
    for agent in getattr(crew, "agents", []) or []:
        agent_tools = []
        for tool in getattr(agent, "tools", []) or []:
            td = _tool_to_dict(tool)
            key = td.get("tool_id") or td.get("id") or td.get("name")
            if key:
                tools[str(key)] = td
                agent_tools.append(key)
        agent_ks_ids = list(getattr(agent, "knowledge_source_ids", []) or [])
        for ks_id in agent_ks_ids:
            ks = ks_by_id.get(ks_id)
            if ks:
                knowledge[str(ks_id)] = _knowledge_to_dict(ks)
        agents.append({
            "id": getattr(agent, "id", None),
            "name": getattr(agent, "role", None),
            "role": getattr(agent, "role", None),
            "goal": getattr(agent, "goal", ""),
            "backstory": getattr(agent, "backstory", ""),
            "allow_delegation": getattr(agent, "allow_delegation", False),
            "verbose": getattr(agent, "verbose", True),
            "cache": getattr(agent, "cache", True),
            "llm_provider_model": getattr(agent, "llm_provider_model", None),
            "temperature": getattr(agent, "temperature", None),
            "max_iter": getattr(agent, "max_iter", None),
            "tool_ids": agent_tools,
            "tools": [tools[str(tid)] for tid in agent_tools if str(tid) in tools],
            "knowledge_source_ids": agent_ks_ids,
        })

    crew_ks_ids = list(getattr(crew, "knowledge_source_ids", []) or [])
    for ks_id in crew_ks_ids:
        ks = ks_by_id.get(ks_id)
        if ks:
            knowledge[str(ks_id)] = _knowledge_to_dict(ks)

    tasks = []
    for task in getattr(crew, "tasks", []) or []:
        agent = getattr(task, "agent", None)
        tasks.append({
            "id": getattr(task, "id", None),
            "name": getattr(task, "description", "Task")[:80],
            "description": getattr(task, "description", ""),
            "expected_output": getattr(task, "expected_output", ""),
            "agent_id": getattr(agent, "id", None) if agent else None,
            "agent_name": getattr(agent, "role", None) if agent else None,
            "async_execution": getattr(task, "async_execution", False),
            "context_from_async_tasks_ids": getattr(task, "context_from_async_tasks_ids", None) or [],
            "context_from_sync_tasks_ids": getattr(task, "context_from_sync_tasks_ids", None) or [],
        })

    return normalize_template_payload({
        "name": getattr(crew, "name", "Template"),
        "description": f"Archived from crew {getattr(crew, 'id', '')}",
        "goal": getattr(crew, "goal", ""),
        "agents": agents,
        "tasks": tasks,
        "tools": list(tools.values()),
        "knowledge_sources": list(knowledge.values()),
        "process": str(getattr(crew, "process", "Proceself._ss.sequential")),
        "verbose": getattr(crew, "verbose", True),
        "memory": getattr(crew, "memory", False),
        "cache": getattr(crew, "cache", True),
        "planning": getattr(crew, "planning", False),
        "planning_llm": getattr(crew, "planning_llm", None),
        "max_rpm": getattr(crew, "max_rpm", 1000),
        "manager_llm": getattr(crew, "manager_llm", None),
        "manager_agent_id": getattr(getattr(crew, "manager_agent", None), "id", None),
        "knowledge_source_ids": crew_ks_ids,
        "source": f"crew:{getattr(crew, 'id', '')}",
    })


def import_template_snapshot_to_live(snapshot: Dict[str, Any], desired_crew_name: Optional[str] = None):
    """Create/update live UI entities from a full template snapshot.

    Existing agents are matched by role/name and overwritten with template values.
    Existing tasks are matched by name/description and overwritten.
    Knowledge sources are matched by name and overwritten.
    Crew name is made unique, because a crew import should create a new crew.
    """
    from app.db import operations as db_utils
    # REMOVED from streamlit import {}
    from my_agent import MyAgent
    from my_task import MyTask
    from my_crew import MyCrew
    from my_knowledge_source import MyKnowledgeSource

    snapshot = normalize_template_payload(snapshot, desired_crew_name)
    self._ss.setdefault("tools", db_utils.load_tools())
    self._ss.setdefault("knowledge_sources", db_utils.load_knowledge_sources())
    self._ss.setdefault("agents", db_utils.load_agents())
    self._ss.setdefault("tasks", db_utils.load_tasks())
    self._ss.setdefault("crews", db_utils.load_crews())

    tools_by_id = {getattr(t, "tool_id", None): t for t in self._ss.tools}
    tools_by_name = {getattr(t, "name", None): t for t in self._ss.tools}

    # Knowledge upsert by name.
    ks_by_name = {getattr(k, "name", "").strip().lower(): k for k in self._ss.knowledge_sources}
    ks_id_map: Dict[str, str] = {}
    for ks_def in snapshot.get("knowledge_sources", []):
        key = _knowledge_key(ks_def)
        existing = ks_by_name.get(key)
        if existing:
            ks = existing
            ks.source_type = ks_def.get("source_type", ks.source_type)
            ks.source_path = ks_def.get("source_path", ks.source_path)
            ks.content = ks_def.get("content", ks.content)
            ks.metadata = ks_def.get("metadata", ks.metadata) or {}
            ks.chunk_size = ks_def.get("chunk_size", ks.chunk_size)
            ks.chunk_overlap = ks_def.get("chunk_overlap", ks.chunk_overlap)
        else:
            ks = MyKnowledgeSource(
                name=ks_def.get("name") or ks_def.get("id") or "Knowledge Source",
                source_type=ks_def.get("source_type"),
                source_path=ks_def.get("source_path"),
                content=ks_def.get("content"),
                metadata=ks_def.get("metadata"),
                chunk_size=ks_def.get("chunk_size"),
                chunk_overlap=ks_def.get("chunk_overlap"),
            )
            self._ss.knowledge_sources.append(ks)
            ks_by_name[key] = ks
        db_utils.save_knowledge_source(ks)
        old_id = ks_def.get("id") or ks_def.get("name")
        if old_id:
            ks_id_map[str(old_id)] = ks.id
        if ks_def.get("name"):
            ks_id_map[str(ks_def.get("name"))] = ks.id

    # Agent upsert by role/name. Template values overwrite existing agent values.
    agents_by_key = {str(getattr(a, "role", "")).strip().lower(): a for a in self._ss.agents}
    agent_id_map: Dict[str, Any] = {}
    imported_agents = []
    for agent_def in snapshot.get("agents", []):
        key = _agent_key(agent_def)
        agent = agents_by_key.get(key)
        tool_refs = _as_list(_first(agent_def.get("tool_ids"), agent_def.get("tools"), default=[]))
        agent_tools = []
        for ref in tool_refs:
            if isinstance(ref, dict):
                ref_id = _first(ref.get("tool_id"), ref.get("id"), ref.get("name"))
                tool = tools_by_id.get(ref_id) or tools_by_name.get(ref.get("name"))
            else:
                tool = tools_by_id.get(ref) or tools_by_name.get(ref)
            if tool:
                agent_tools.append(tool)
        old_ks_ids = _as_list(agent_def.get("knowledge_source_ids"))
        for embedded in _as_list(_first(agent_def.get("knowledge_sources"), agent_def.get("knowledge"), default=[])):
            if isinstance(embedded, dict):
                old_ks_ids.append(_first(embedded.get("id"), embedded.get("name")))
        new_ks_ids = [ks_id_map.get(str(x), str(x)) for x in old_ks_ids if x]
        if agent:
            agent.role = _first(agent_def.get("role"), agent_def.get("name"), default=agent.role)
            agent.goal = agent_def.get("goal", agent.goal)
            agent.backstory = agent_def.get("backstory", agent.backstory)
            agent.allow_delegation = agent_def.get("allow_delegation", getattr(agent, "allow_delegation", False))
            agent.verbose = agent_def.get("verbose", getattr(agent, "verbose", True))
            agent.cache = agent_def.get("cache", getattr(agent, "cache", True))
            agent.llm_provider_model = agent_def.get("llm_provider_model", getattr(agent, "llm_provider_model", None))
            agent.temperature = agent_def.get("temperature", getattr(agent, "temperature", None))
            agent.max_iter = agent_def.get("max_iter", getattr(agent, "max_iter", None))
            agent.tools = agent_tools
            agent.knowledge_source_ids = new_ks_ids
        else:
            agent = MyAgent(
                role=_first(agent_def.get("role"), agent_def.get("name"), default="Agent"),
                goal=agent_def.get("goal", ""),
                backstory=agent_def.get("backstory", ""),
                allow_delegation=agent_def.get("allow_delegation", False),
                verbose=agent_def.get("verbose", True),
                cache=agent_def.get("cache", True),
                llm_provider_model=agent_def.get("llm_provider_model"),
                temperature=agent_def.get("temperature"),
                max_iter=agent_def.get("max_iter"),
                tools=agent_tools,
                knowledge_source_ids=new_ks_ids,
            )
            self._ss.agents.append(agent)
            agents_by_key[key] = agent
        db_utils.save_agent(agent)
        imported_agents.append(agent)
        for old in [agent_def.get("id"), agent_def.get("name"), agent_def.get("role")]:
            if old:
                agent_id_map[str(old)] = agent

    default_agent = imported_agents[0] if imported_agents else (self._ss.agents[0] if self._ss.agents else None)

    # Task upsert by name/description. Template values overwrite existing task.
    tasks_by_key = {str(getattr(t, "description", "")).strip().lower(): t for t in self._ss.tasks}
    task_id_map: Dict[str, Any] = {}
    imported_tasks = []
    for task_def in snapshot.get("tasks", []):
        key = _task_key(task_def)
        task = tasks_by_key.get(key)
        agent_ref = _first(task_def.get("agent_id"), task_def.get("agent_name"), task_def.get("agent"))
        agent = agent_id_map.get(str(agent_ref)) if agent_ref is not None else None
        if agent is None and isinstance(task_def.get("agent"), dict):
            agent = agent_id_map.get(str(_first(task_def["agent"].get("id"), task_def["agent"].get("name"), task_def["agent"].get("role"))))
        agent = agent or default_agent
        if task:
            task.description = task_def.get("description") or task_def.get("name") or task.description
            task.expected_output = task_def.get("expected_output", task.expected_output)
            task.agent = agent
            task.async_execution = task_def.get("async_execution", getattr(task, "async_execution", False))
            task.context_from_async_tasks_ids = _as_list(task_def.get("context_from_async_tasks_ids")) or None
            task.context_from_sync_tasks_ids = _as_list(task_def.get("context_from_sync_tasks_ids")) or None
        else:
            task = MyTask(
                description=task_def.get("description") or task_def.get("name") or "Task",
                expected_output=task_def.get("expected_output", ""),
                agent=agent,
                async_execution=task_def.get("async_execution", False),
                context_from_async_tasks_ids=_as_list(task_def.get("context_from_async_tasks_ids")) or None,
                context_from_sync_tasks_ids=_as_list(task_def.get("context_from_sync_tasks_ids")) or None,
            )
            self._ss.tasks.append(task)
            tasks_by_key[key] = task
        db_utils.save_task(task)
        imported_tasks.append(task)
        for old in [task_def.get("id"), task_def.get("name"), task_def.get("description")]:
            if old:
                task_id_map[str(old)] = task

    # Remap task context IDs after all tasks exilogger.
    for task in imported_tasks:
        if task.context_from_async_tasks_ids:
            task.context_from_async_tasks_ids = [getattr(task_id_map.get(str(x)), "id", x) for x in task.context_from_async_tasks_ids]
        if task.context_from_sync_tasks_ids:
            task.context_from_sync_tasks_ids = [getattr(task_id_map.get(str(x)), "id", x) for x in task.context_from_sync_tasks_ids]
        db_utils.save_task(task)

    crew_name = _unique_name(desired_crew_name or snapshot.get("name") or "Imported Crew", [c.name for c in self._ss.crews], sep="_")
    crew = MyCrew(
        name=crew_name,
        agents=imported_agents,
        tasks=imported_tasks,
        process=snapshot.get("process", "Proceself._ss.sequential"),
        verbose=snapshot.get("verbose", True),
        memory=snapshot.get("memory", False),
        cache=snapshot.get("cache", True),
        planning=snapshot.get("planning", False),
        planning_llm=snapshot.get("planning_llm"),
        max_rpm=snapshot.get("max_rpm", 1000),
        manager_llm=snapshot.get("manager_llm"),
        knowledge_source_ids=[ks_id_map.get(str(x), str(x)) for x in _as_list(snapshot.get("knowledge_source_ids")) if x],
    )
    db_utils.save_crew(crew)
    self._ss.crews.append(crew)
    return crew


def archive_crew_to_template_and_prune_live(crew: Any, template_name: str, category_id=None) -> Tuple[Dict[str, Any], Dict[str, int]]:
    """Return full snapshot and remove live entities only when unshared.

    The caller persists the snapshot to crew_templates. This function updates the
    JSON entity store and session_state after snapshot creation.
    """
    from app.db import operations as db_utils
    # REMOVED from streamlit import {}

    self._ss.setdefault("crews", db_utils.load_crews())
    self._ss.setdefault("agents", db_utils.load_agents())
    self._ss.setdefault("tasks", db_utils.load_tasks())
    self._ss.setdefault("knowledge_sources", db_utils.load_knowledge_sources())
    self._ss.setdefault("tools", db_utils.load_tools())

    snapshot = build_template_snapshot_from_crew(crew, self._ss.tools, self._ss.knowledge_sources)
    snapshot["name"] = template_name
    snapshot["category_id"] = category_id

    other_crews = [c for c in self._ss.crews if c.id != crew.id]
    other_agent_ids = {a.id for c in other_crews for a in getattr(c, "agents", []) or []}
    other_task_ids = {t.id for c in other_crews for t in getattr(c, "tasks", []) or []}
    other_crew_ks_ids = {ks for c in other_crews for ks in getattr(c, "knowledge_source_ids", []) or []}
    other_agent_ks_ids = {ks for a in self._ss.agents if a.id in other_agent_ids for ks in getattr(a, "knowledge_source_ids", []) or []}
    protected_ks_ids = other_crew_ks_ids | other_agent_ks_ids

    removed = {"crews": 0, "agents": 0, "tasks": 0, "knowledge_sources": 0}

    # Remove crew itself from live system.
    self._ss.crews = [c for c in self._ss.crews if c.id != crew.id]
    db_utils.delete_entity("crew", crew.id)
    removed["crews"] = 1

    # Remove tasks only if not used by another crew.
    for task in list(getattr(crew, "tasks", []) or []):
        if task.id in other_task_ids:
            continue
        self._ss.tasks = [t for t in self._ss.tasks if t.id != task.id]
        db_utils.delete_entity("task", task.id)
        removed["tasks"] += 1

    # Remove agents only if not used by another crew.
    removed_agent_ids = set()
    for agent in list(getattr(crew, "agents", []) or []):
        if agent.id in other_agent_ids:
            continue
        removed_agent_ids.add(agent.id)
        self._ss.agents = [a for a in self._ss.agents if a.id != agent.id]
        db_utils.delete_entity("agent", agent.id)
        removed["agents"] += 1

    # Remove knowledge only if not used by other crews/agents and only belonged to removed/archive crew scope.
    crew_ks_ids = set(getattr(crew, "knowledge_source_ids", []) or [])
    agent_ks_ids = {ks for a in getattr(crew, "agents", []) or [] for ks in getattr(a, "knowledge_source_ids", []) or []}
    for ks_id in crew_ks_ids | agent_ks_ids:
        if ks_id in protected_ks_ids:
            continue
        self._ss.knowledge_sources = [ks for ks in self._ss.knowledge_sources if ks.id != ks_id]
        db_utils.delete_entity("knowledge_source", ks_id)
        removed["knowledge_sources"] += 1

    return snapshot, removed
