import logging

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from backend.band.registry import AgentRegistry
from backend.band.supervisor import AgentSupervisor
from backend.config import get_settings
from backend.inference.client import InferenceClient
from backend.pipeline import (
    PHASE_OWNER,
    MatterPhase,
    PipelineRoute,
    phases_for_route,
    route_for_objective,
)
from backend.plans import plans_summary

logger = logging.getLogger(__name__)

router = APIRouter()

_registry = AgentRegistry()
_supervisor = AgentSupervisor(_registry)


def get_registry() -> AgentRegistry:
    return _registry


def get_supervisor() -> AgentSupervisor:
    return _supervisor


class PromptTestRequest(BaseModel):
    agent_key: str
    user_message: str = Field(..., min_length=1)


class PromptTestResponse(BaseModel):
    agent_key: str
    mention: str
    inference_model: str
    output: str


class RoutePreviewRequest(BaseModel):
    objective: str = Field(..., min_length=1)


@router.get("/health")
async def health() -> dict:
    settings = get_settings()
    return {
        "status": "ok",
        "stack": {
            "band": "pro",
            "featherless": "premium",
            "aiml": "pay_as_you_go",
        },
        "inference_provider": settings.inference_provider,
        "featherless_model": settings.featherless_model,
        "featherless_synthesis_model": settings.featherless_synthesis_model,
        "aiml_model": settings.aiml_model,
        "aiml_synthesis_model": settings.aiml_synthesis_model,
        **_registry.status_summary(),
    }


@router.get("/plans")
async def plans() -> dict:
    return plans_summary()


@router.get("/agents")
async def list_agents() -> dict:
    return {"agents": _registry.to_api_list()}


@router.get("/agents/{key}")
async def get_agent(key: str) -> dict:
    agent = _registry.get(key)
    if not agent:
        raise HTTPException(status_code=404, detail=f"Unknown agent key: {key}")
    return {
        "key": agent.key,
        "mention": agent.mention,
        "office": agent.office.value,
        "kind": agent.kind.value,
        "model_tier": agent.model_tier.value,
        "inference_model": agent.inference_model,
        "enabled": agent.enabled,
        "credentials_configured": agent.credentials_configured,
        "prompt_file": agent.prompt,
    }


@router.get("/agents/{key}/prompt")
async def get_agent_prompt(key: str) -> dict:
    agent = _registry.get(key)
    if not agent:
        raise HTTPException(status_code=404, detail=f"Unknown agent key: {key}")
    return {
        "key": agent.key,
        "mention": agent.mention,
        "system_prompt": _registry.system_prompt(agent),
    }


@router.post("/agents/test-prompt", response_model=PromptTestResponse)
async def test_agent_prompt(body: PromptTestRequest) -> PromptTestResponse:
    agent = _registry.get(body.agent_key)
    if not agent:
        raise HTTPException(status_code=404, detail=f"Unknown agent key: {body.agent_key}")

    inference = InferenceClient(model=agent.inference_model, tier=agent.model_tier.value)
    output = await inference.complete(
        _registry.system_prompt(agent),
        body.user_message,
        temperature=agent.temperature,
        max_tokens=agent.max_tokens,
    )
    return PromptTestResponse(
        agent_key=agent.key,
        mention=agent.mention,
        inference_model=agent.inference_model,
        output=output,
    )


@router.post("/supervisor/start")
async def supervisor_start() -> dict:
    return await _supervisor.start_all(only_ready=True)


@router.post("/supervisor/stop")
async def supervisor_stop() -> dict:
    await _supervisor.stop_all()
    return {"status": "stopped"}


@router.get("/supervisor/status")
async def supervisor_status() -> dict:
    return _supervisor.summary()


@router.get("/pipeline")
async def pipeline_info() -> dict:
    return {
        "phases": [{"phase": p.value, "owner": PHASE_OWNER[p]} for p in MatterPhase],
        "routes": {
            "full": [p.value for p in phases_for_route(PipelineRoute.FULL)],
            "research_only": [p.value for p in phases_for_route(PipelineRoute.RESEARCH_ONLY)],
            "draft_only": [p.value for p in phases_for_route(PipelineRoute.DRAFT_ONLY)],
        },
    }


@router.post("/pipeline/route")
async def preview_route(body: RoutePreviewRequest) -> dict:
    route = route_for_objective(body.objective)
    return {
        "objective": body.objective,
        "route": route.value,
        "phases": [p.value for p in phases_for_route(route)],
    }
