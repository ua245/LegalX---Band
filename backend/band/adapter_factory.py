from typing import Any

from backend.config import get_settings
from backend.schemas.agent_config import AgentConfigEntry


def build_thenvoi_adapter(agent: AgentConfigEntry, system_prompt: str) -> Any:
    from langchain_openai import ChatOpenAI
    from langgraph.checkpoint.memory import InMemorySaver
    from thenvoi.adapters import LangGraphAdapter

    settings = get_settings()
    if not settings.inference_api_key:
        msg = "Set FEATHERLESS_API_KEY or AIML_API_KEY"
        raise RuntimeError(msg)

    llm = ChatOpenAI(
        model=agent.inference_model,
        api_key=settings.inference_api_key,
        base_url=settings.inference_base_url,
        temperature=agent.temperature,
        max_tokens=agent.max_tokens,
    )
    return LangGraphAdapter(
        llm=llm,
        checkpointer=InMemorySaver(),
        custom_section=system_prompt,
    )


def create_band_agent(agent: AgentConfigEntry, system_prompt: str) -> Any:
    from thenvoi import Agent

    settings = get_settings()
    adapter = build_thenvoi_adapter(agent, system_prompt)
    return Agent.create(
        adapter=adapter,
        agent_id=agent.band_agent_id,
        api_key=agent.band_api_key,
        ws_url=settings.band_ws_url,
        rest_url=settings.band_rest_base,
    )
