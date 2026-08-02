"""Agent model — runtime port.

Originally: build/shared/my_agent.py
Stripped:
  - ``import streamlit as st`` and ``from streamlit import session_state as ss``
  - ``self.edit`` property/setter backed by ``ss[self.edit_key]`` → plain attribute
  - ``st.warning(...)`` calls in ``is_valid`` and ``draw``
  - the entire ``draw()`` UI method (≈115 LOC of streamlit widgets)
  - the Streamlit-coupled ``set_editable`` callback
  - inline ``import env_store`` + ``list_env_vars`` UI list (was streamlit-only)

The runtime surface kept:
  * ``__init__`` (no session-state init)
  * ``get_shizoai_agent(knowledge_sources=None)`` — accept knowledge_sources
    as a parameter rather than reading from ``ss``
  * ``is_valid()`` — raises ValueError instead of st.warning
  * ``validate_llm_provider_model()``
  * ``delete()`` — simplified to a DB delete
  * ``get_tool_display_name()`` — pure helper
"""
from crewai import Agent
from app.runtime.utils import rnd_id, save_agent, delete_agent
from app.llm.llms import llm_providers_and_models, create_llm
from datetime import datetime
from app.runtime.i18n import t


class MyAgent:
    def __init__(self, id=None, role=None, backstory=None, goal=None,
                 temperature=None, allow_delegation=False, verbose=False,
                 cache=None, llm_provider_model=None, max_iter=None,
                 created_at=None, tools=None, knowledge_source_ids=None,
                 category_id=None, env_var_names=None):
        self.id = id or "A_" + rnd_id()
        self.role = role or t('agent.default_role')
        self.backstory = backstory or t('agent.default_backstory')
        self.goal = goal or t('agent.default_goal')
        self.temperature = temperature or 0.1
        self.allow_delegation = allow_delegation if allow_delegation is not None else False
        self.verbose = verbose if verbose is not None else True
        self.llm_provider_model = (
            llm_providers_and_models()[0] if llm_provider_model is None
            else llm_provider_model
        )
        self.created_at = created_at or datetime.now().isoformat()
        self.tools = tools or []
        self.max_iter = max_iter or 25
        self.cache = cache if cache is not None else True
        self.category_id = category_id
        self.knowledge_source_ids = knowledge_source_ids or []
        self.env_var_names = env_var_names or []
        # Plain attribute replacing the old ``ss[self.edit_key]`` flag.
        self._edit = False

    def get_shizoai_agent(self, knowledge_sources: list | None = None) -> Agent:
        """Build a CrewAI Agent for runtime execution.

        Args:
            knowledge_sources: list of MyKnowledgeSource instances. The OLD
                implementation looked them up via ``ss.knowledge_sources``;
                we now take them as a parameter so the runtime caller is
                in full control of the lookup.
        """
        llm = create_llm(self.llm_provider_model, temperature=self.temperature)
        tools = [tool.create_tool() for tool in self.tools]

        resolved_knowledge_sources = []
        if knowledge_sources is not None and self.knowledge_source_ids:
            valid_knowledge_source_ids = []
            for ks_id in self.knowledge_source_ids:
                ks = next((k for k in knowledge_sources if k.id == ks_id), None)
                if ks:
                    try:
                        resolved_knowledge_sources.append(ks.get_shizoai_knowledge_source())
                        valid_knowledge_source_ids.append(ks_id)
                    except Exception as e:
                        print(f"Error loading knowledge source {ks.id}: {str(e)}")
            # Persist any pruning of invalid IDs (mirrors OLD behaviour)
            if len(valid_knowledge_source_ids) != len(self.knowledge_source_ids):
                self.knowledge_source_ids = valid_knowledge_source_ids
                save_agent(self)
        elif knowledge_sources is None and self.knowledge_source_ids:
            # Backward-compat: if no list provided, leave knowledge_sources empty
            # (we cannot fall back to a global session_state any more).
            pass

        if resolved_knowledge_sources:
            print(f"Loaded {len(resolved_knowledge_sources)} knowledge sources for agent {self.id}")
            print(resolved_knowledge_sources)

        return Agent(
            role=self.role,
            backstory=self.backstory,
            goal=self.goal,
            allow_delegation=self.allow_delegation,
            verbose=self.verbose,
            max_iter=self.max_iter,
            cache=self.cache,
            tools=tools,
            llm=llm,
            knowledge_sources=resolved_knowledge_sources if resolved_knowledge_sources else None
        )

    def delete(self):
        """Remove this agent from the DB store.

        The OLD ``delete()`` also removed the agent from the in-memory
        ``ss.agents`` list; the runtime port doesn't have that global
        list, so the caller is responsible for keeping any local cache
        in sync.
        """
        delete_agent(self.id)

    def get_tool_display_name(self, tool):
        first_param_name = tool.get_parameter_names()[0] if tool.get_parameter_names() else None
        first_param_value = tool.parameters.get(first_param_name, '') if first_param_name else ''
        return f"{tool.name} ({first_param_value if first_param_value else tool.tool_id})"

    def is_valid(self, show_warning: bool = False):
        for tool in self.tools:
            if not tool.is_valid(show_warning=show_warning):
                if show_warning:
                    raise ValueError(
                        f"Invalid tool {getattr(tool, 'name', '?')} on agent {self.role}"
                    )
                return False
        return True

    def validate_llm_provider_model(self):
        available_models = llm_providers_and_models()
        if self.llm_provider_model not in available_models:
            self.llm_provider_model = available_models[0]

    # Streamlit-only ``draw()`` and ``set_editable()`` methods removed.
    # The runtime port exposes the data; UI re-rendering belongs in the
    # webui package.
