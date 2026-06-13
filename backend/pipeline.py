"""Shared matter pipeline — single source of truth for phase routing."""

from enum import Enum


class MatterPhase(str, Enum):
    INTAKE = "intake"
    RESEARCH = "research"
    ANALYSIS = "analysis"
    DRAFT = "draft"
    DELIVER = "deliver"


class PipelineRoute(str, Enum):
    FULL = "full"
    RESEARCH_ONLY = "research_only"
    DRAFT_ONLY = "draft_only"


# Phase → owning agent mention
PHASE_OWNER: dict[MatterPhase, str] = {
    MatterPhase.INTAKE: "@Orchestrator",
    MatterPhase.RESEARCH: "@Research Agent",
    MatterPhase.ANALYSIS: "@Analysis Agent",
    MatterPhase.DRAFT: "@Drafting Agent",
    MatterPhase.DELIVER: "@Orchestrator",
}

# Parallel groups: phases that may run concurrently
PARALLEL_GROUPS: dict[PipelineRoute, list[list[MatterPhase]]] = {
    PipelineRoute.FULL: [
        [MatterPhase.INTAKE],
        [MatterPhase.RESEARCH, MatterPhase.ANALYSIS],
        [MatterPhase.DRAFT],
        [MatterPhase.DELIVER],
    ],
    PipelineRoute.RESEARCH_ONLY: [
        [MatterPhase.INTAKE],
        [MatterPhase.RESEARCH],
        [MatterPhase.DELIVER],
    ],
    PipelineRoute.DRAFT_ONLY: [
        [MatterPhase.INTAKE],
        [MatterPhase.DRAFT],
        [MatterPhase.DELIVER],
    ],
}


def route_for_objective(objective: str) -> PipelineRoute:
    """Keyword-based route selection (mirrors Orchestrator prompt shortcuts)."""
    lower = objective.lower()
    draft_only = any(w in lower for w in ("draft", "redline", "revise")) and not any(
        w in lower for w in ("contract", "agreement", "clause", "review", "risk", "compliance")
    )
    research_only = any(
        w in lower
        for w in (
            "statute",
            "regulation",
            "legislation",
            "what does",
            "case law",
            "precedent",
            "what is the law",
        )
    ) and not any(w in lower for w in ("contract", "agreement", "clause", "review", "indemnity"))

    if draft_only:
        return PipelineRoute.DRAFT_ONLY
    if research_only:
        return PipelineRoute.RESEARCH_ONLY
    return PipelineRoute.FULL


def phases_for_route(route: PipelineRoute) -> list[MatterPhase]:
    groups = PARALLEL_GROUPS[route]
    seen: list[MatterPhase] = []
    for group in groups:
        for phase in group:
            if phase not in seen:
                seen.append(phase)
    return seen


def owner_for_phase(phase: MatterPhase) -> str:
    return PHASE_OWNER[phase]
