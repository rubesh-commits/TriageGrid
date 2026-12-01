"""Orchestrator running the five agents in sequence."""

from __future__ import annotations

from app.agents.base import AgentResult, AnalysisContext
from app.agents.damage_analyst import DamageAnalystAgent
from app.agents.image_interpreter import ImageInterpreterAgent
from app.agents.prioritiser import PrioritiserAgent
from app.agents.response_planner import ResponsePlannerAgent
from app.agents.spatial_reasoner import SpatialReasonerAgent
from app.config import settings
from app.core.detector import Detector
from app.core.loaders import AppData


def run_analysis(
    data: AppData,
    weights: dict[str, float] | None = None,
    detector: Detector | None = None,
) -> dict:
    """Execute the five-agent pipeline and return trace, ranked zones, and deployment plan."""
    w = weights if weights is not None else settings.scoring_weights
    context = AnalysisContext(data=data, weights=w, detector=detector)

    agents = [
        ImageInterpreterAgent(),
        DamageAnalystAgent(),
        SpatialReasonerAgent(),
        PrioritiserAgent(),
        ResponsePlannerAgent(),
    ]

    trace: list[dict] = []
    for agent in agents:
        result: AgentResult = agent.run(context)
        trace.append(result.model_dump())

    return {
        "weights": w,
        "trace": trace,
        "ranked_zones": context.ranked_zones,
        "deployment_plan": context.deployment_plan,
        "zone_damage": context.zone_damage,
        "zone_spatial": context.zone_spatial,
    }
