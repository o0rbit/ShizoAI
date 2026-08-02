"""Task model — runtime port.

Originally: build/shared/my_task.py
Stripped:
  - ``import streamlit as st`` and ``from streamlit import session_state as ss``
  - session-state lookup for default agent in ``__init__``
  - ``self.edit`` property/setter backed by ``ss[self.edit_key]`` → plain attribute
  - ``st.warning(...)`` calls in ``is_valid`` and ``draw``
  - the entire ``draw()`` UI method
  - the Streamlit-coupled ``set_editable`` callback

The runtime surface kept:
  * ``__init__`` (no implicit session-state default)
  * ``get_shizoai_task(...)`` — pure CrewAI Task construction
  * ``is_valid()`` — raises ValueError instead of st.warning
  * ``delete()`` — simplified to a DB delete
"""
from crewai import Task
from app.runtime.utils import rnd_id, save_task, delete_task
from datetime import datetime
from app.runtime.i18n import t


class MyTask:
    def __init__(self, id=None, description=None, expected_output=None, agent=None,
                 async_execution=None, created_at=None,
                 context_from_async_tasks_ids=None, context_from_sync_tasks_ids=None,
                 category_id=None, **kwargs):
        self.id = id or "T_" + rnd_id()
        self.description = description or (
            "Identify the next big trend in AI. Focus on identifying pros and cons "
            "and the overall narrative."
        )
        self.expected_output = expected_output or (
            "A comprehensive 3 paragraphs long report on the latest AI trends."
        )
        # In the OLD code the default agent was looked up from
        # ``ss.agents``. The runtime port no longer has session state;
        # callers must pass an explicit agent (or accept None).
        self.agent = agent
        self.async_execution = async_execution or False
        self.context_from_async_tasks_ids = context_from_async_tasks_ids or None
        self.context_from_sync_tasks_ids = context_from_sync_tasks_ids or None
        self.category_id = category_id
        self.created_at = created_at or datetime.now().isoformat()
        # Plain attribute replacing the old ``ss[self.edit_key]`` flag.
        self._edit = False

    def get_shizoai_task(self, context_from_async_tasks=None, context_from_sync_tasks=None) -> Task:
        context = []
        if context_from_async_tasks:
            context.extend(context_from_async_tasks)
        if context_from_sync_tasks:
            context.extend(context_from_sync_tasks)

        if context:
            return Task(
                description=self.description,
                expected_output=self.expected_output,
                async_execution=self.async_execution,
                agent=self.agent.get_shizoai_agent(),
                context=context,
            )
        return Task(
            description=self.description,
            expected_output=self.expected_output,
            async_execution=self.async_execution,
            agent=self.agent.get_shizoai_agent(),
        )

    def delete(self):
        """Remove this task from the DB store."""
        delete_task(self.id)

    def is_valid(self, show_warning: bool = False):
        if not self.agent:
            if show_warning:
                raise ValueError(f"Task {self.description} has no agent")
            return False
        if not self.agent.is_valid(show_warning):
            return False
        return True

    # Streamlit-only ``draw()`` and ``set_editable()`` methods removed.
