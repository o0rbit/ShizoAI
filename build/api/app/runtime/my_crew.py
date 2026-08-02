"""Crew model — runtime port.

Originally: build/shared/my_crew.py
Stripped:
  - ``import streamlit as st`` and ``from streamlit import session_state as ss``
  - ``self.edit`` and ``self.tasks_order`` properties backed by
    ``ss[self.edit_key]`` / ``ss[self.tasks_order_key]`` → plain attributes
  - ``st.warning(...)`` calls in ``is_valid``
  - the entire ``draw()`` UI method (~130 LOC of streamlit widgets)
  - the entire ``draw_delete_dialog()`` UI method (with ``@st.dialog``)
  - ``analyze_dependencies()`` (required ``ss.crews`` / ``ss.tasks``)
  - ``request_delete_modal`` / ``clear_delete_modal`` (UI flag in ss)
  - ``update_name`` / ``update_process`` / ``update_tasks`` /
    ``update_verbose`` / ``update_agents`` / ``update_manager_llm`` /
    ``update_manager_agent`` / ``update_memory`` / ``update_max_rpm`` /
    ``update_cache`` / ``update_planning`` / ``update_planning_llm``
    (these were all Streamlit ``on_change`` callbacks reading from
    ``ss[f'..._{self.id}']`` — not meaningful without a widget).
  - ``fix_columns_width`` UI helper
  - In-memory ``ss.crews = [...]`` mutation in ``delete()``

Refactored:
  * ``get_shizoai_crew(knowledge_sources=None, *args, **kwargs)`` now
    takes a list of MyKnowledgeSource objects (default empty list)
    rather than reading from ``ss.knowledge_sources``.
  * The tasks-order tracking is now a plain list attribute
    (``self._tasks_order``) on the instance — there is no per-id
    global session state.

The runtime surface kept:
  * ``__init__`` (no session-state init; default values for everything)
  * ``get_shizoai_crew(knowledge_sources, *args, **kwargs)`` — the
    core execution entry point
  * ``is_valid()`` (raises ValueError instead of st.warning)
  * ``validate_manager_llm`` / ``validate_planning_llm`` — purge stale
    model names
  * ``set_knowledge_source_ids(ids)`` — pure setter that also persists
    (replaces the UI-side ``update_knowledge_sources`` callback)
  * ``delete()`` — simplified to a DB delete
"""
from crewai import Crew, Process
from app.runtime.utils import rnd_id, save_crew, delete_crew
from app.llm.llms import llm_providers_and_models, create_llm, format_llm_option
from datetime import datetime
from app.runtime.i18n import t


class MyCrew:
    def __init__(self, id=None, name=None, agents=None, tasks=None, process=None,
                 cache=None, max_rpm=None, verbose=None, manager_llm=None,
                 manager_agent=None, created_at=None, memory=None, planning=None,
                 planning_llm=None, knowledge_source_ids=None, category_id=None):
        self.id = id or "C_" + rnd_id()
        self.name = name or "Crew 1"
        self.agents = agents or []
        self.tasks = tasks or []
        self.process = process or Process.sequential
        self.verbose = bool(verbose) if verbose is not None else True
        self.manager_llm = manager_llm
        self.manager_agent = manager_agent
        self.memory = memory if memory is not None else False
        self.cache = cache if cache is not None else True
        self.max_rpm = max_rpm or 1000
        self.planning = planning if planning is not None else False
        self.planning_llm = planning_llm
        self.created_at = created_at or datetime.now().isoformat()
        self.category_id = category_id
        self.knowledge_source_ids = knowledge_source_ids or []
        # Plain attributes replacing the old ``ss[self.edit_key]`` /
        # ``ss[self.tasks_order_key]`` flags.
        self._edit = False
        self._tasks_order = [task.id for task in self.tasks]

    # The OLD ``@property edit`` / ``@edit.setter`` and
    # ``tasks_order`` getters are gone — callers use ``self._edit``
    # and ``self._tasks_order`` directly (or ``set_knowledge_source_ids``).

    def get_shizoai_crew(self, knowledge_sources: list | None = None, *args, **kwargs) -> Crew:
        """Build a CrewAI Crew for runtime execution.

        Args:
            knowledge_sources: list of MyKnowledgeSource objects. The OLD
                implementation looked them up via ``ss.knowledge_sources``;
                we now take them as a parameter (default empty list).
            *args, **kwargs: forwarded to ``crewai.Crew``.
        """
        shizoai_agents = [agent.get_shizoai_agent() for agent in self.agents]

        # Create a dictionary to hold the Task objects
        task_objects = {}

        def create_task(task):
            if task.id in task_objects:
                return task_objects[task.id]

            context_tasks = []
            if task.async_execution or task.context_from_async_tasks_ids or task.context_from_sync_tasks_ids:
                for context_task_id in (task.context_from_async_tasks_ids or []) + (task.context_from_sync_tasks_ids or []):
                    if context_task_id not in task_objects:
                        context_task = next((t for t in self.tasks if t.id == context_task_id), None)
                        if context_task:
                            context_tasks.append(create_task(context_task))
                        else:
                            print(f"Warning: Context task with id {context_task_id} not found for task {task.id}")
                    else:
                        context_tasks.append(task_objects[context_task_id])

            # Only pass context if it's an async task or if specific context is defined
            if task.async_execution or context_tasks:
                shizoai_task = task.get_shizoai_task(context_from_async_tasks=context_tasks)
            else:
                shizoai_task = task.get_shizoai_task()

            task_objects[task.id] = shizoai_task
            return shizoai_task

        # Create all tasks, resolving dependencies recursively
        for task in self.tasks:
            create_task(task)

        # Collect the final list of tasks in the original order
        shizoai_tasks = [task_objects[task.id] for task in self.tasks]

        # Resolve knowledge sources from the explicit list parameter
        knowledge_sources = knowledge_sources or []
        resolved_knowledge_sources = []
        if self.knowledge_source_ids:
            valid_knowledge_source_ids = []
            for ks_id in self.knowledge_source_ids:
                ks = next((k for k in knowledge_sources if k.id == ks_id), None)
                if ks:
                    try:
                        resolved_knowledge_sources.append(ks.get_shizoai_knowledge_source())
                        valid_knowledge_source_ids.append(ks_id)
                    except Exception as e:
                        print(f"Error loading knowledge source {ks.id}: {str(e)}")
            if len(valid_knowledge_source_ids) != len(self.knowledge_source_ids):
                self.knowledge_source_ids = valid_knowledge_source_ids
                save_crew(self)

        # Create the crew with knowledge sources
        if self.manager_llm:
            crew_params = {
                'agents': shizoai_agents,
                'tasks': shizoai_tasks,
                'cache': self.cache,
                'process': self.process,
                'max_rpm': self.max_rpm,
                'verbose': self.verbose,
                'manager_llm': create_llm(self.manager_llm),
                'memory': self.memory,
                'planning': self.planning,
                'knowledge_sources': resolved_knowledge_sources if resolved_knowledge_sources else None,
            }
            if self.planning and self.planning_llm:
                crew_params['planning_llm'] = create_llm(self.planning_llm)
            crew_params.update(kwargs)
            return Crew(*args, **crew_params)
        elif self.manager_agent:
            crew_params = {
                'agents': shizoai_agents,
                'tasks': shizoai_tasks,
                'cache': self.cache,
                'process': self.process,
                'max_rpm': self.max_rpm,
                'verbose': self.verbose,
                'manager_agent': self.manager_agent.get_shizoai_agent(),
                'memory': self.memory,
                'planning': self.planning,
                'knowledge_sources': resolved_knowledge_sources if resolved_knowledge_sources else None,
            }
            if self.planning and self.planning_llm:
                crew_params['planning_llm'] = create_llm(self.planning_llm)
            crew_params.update(kwargs)
            return Crew(*args, **crew_params)

        crew_params = {
            'agents': shizoai_agents,
            'tasks': shizoai_tasks,
            'cache': self.cache,
            'process': self.process,
            'max_rpm': self.max_rpm,
            'verbose': self.verbose,
            'memory': self.memory,
            'planning': self.planning,
            'knowledge_sources': resolved_knowledge_sources if resolved_knowledge_sources else None,
        }
        if self.planning and self.planning_llm:
            crew_params['planning_llm'] = create_llm(self.planning_llm)
        crew_params.update(kwargs)
        return Crew(*args, **crew_params)

    def set_knowledge_source_ids(self, ids: list) -> None:
        """Pure setter replacing the OLD ``update_knowledge_sources`` callback.

        Updates ``self.knowledge_source_ids`` and persists the crew to the DB.
        """
        self.knowledge_source_ids = list(ids)
        save_crew(self)

    def delete(self) -> None:
        """Remove this crew from the DB store."""
        delete_crew(self.id)

    def is_valid(self, show_warning: bool = False):
        if len(self.agents) == 0:
            if show_warning:
                raise ValueError(t('warning.crew_no_agents', name=self.name))
            return False
        if len(self.tasks) == 0:
            if show_warning:
                raise ValueError(t('warning.crew_no_tasks', name=self.name))
            return False
        for agent in self.agents:
            if not agent.is_valid(show_warning=show_warning):
                return False
        for task in self.tasks:
            if not task.is_valid(show_warning=show_warning):
                return False
        if self.process == Process.hierarchical and not (self.manager_llm or self.manager_agent):
            if show_warning:
                raise ValueError(t('warning.crew_no_manager', name=self.name))
            return False
        if self.planning and not self.planning_llm:
            if show_warning:
                raise ValueError(t('warning.crew_no_planning_llm', name=self.name))
            return False
        return True

    def validate_manager_llm(self):
        available_models = llm_providers_and_models()
        if self.manager_llm is not None and self.manager_llm not in available_models:
            self.manager_llm = None

    def validate_planning_llm(self):
        available_models = llm_providers_and_models()
        if self.planning_llm is not None and self.planning_llm not in available_models:
            self.planning_llm = None

    # The following methods were Streamlit-only UI handlers and have been
    # removed in the runtime port:
    #   - draw(expanded, buttons)
    #   - set_editable(edit)
    #   - update_knowledge_sources / update_name / update_process /
    #     update_tasks / update_verbose / update_agents /
    #     update_manager_llm / update_manager_agent / update_memory /
    #     update_max_rpm / update_cache / update_planning /
    #     update_planning_llm
    #   - analyze_dependencies
    #   - request_delete_modal / clear_delete_modal / draw_delete_dialog
    # The webui package can re-implement UI affordances by mutating the
    # instance attributes directly (e.g. ``crew.name = "…"``) and then
    # calling ``save_crew(crew)``.
