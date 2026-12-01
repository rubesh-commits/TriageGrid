"""Base types and protocol for ResQNet agents."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol

from pydantic import BaseModel

from app.core.loaders import AppData


class AgentResult(BaseModel):
    """Structured output returned by each agent."""

    agent: str
    inputs_summary: str
    outputs: dict[str, Any]
    rationale: str
    evidence_ids: list[str]
    duration_ms: float


@dataclass
class AnalysisContext:
    """Shared mutable context passed through the five-agent pipeline."""

    data: AppData
    weights: dict[str, float]
    georeferenced_detections: list[dict[str, Any]] = field(default_factory=list)
    zone_damage: dict[str, dict[str, Any]] = field(default_factory=dict)
    zone_spatial: dict[str, dict[str, Any]] = field(default_factory=dict)
    ranked_zones: list[dict[str, Any]] = field(default_factory=list)
    deployment_plan: dict[str, Any] = field(default_factory=dict)


class Agent(Protocol):
    """Protocol implemented by all five specialised agents."""

    name: str

    def run(self, context: AnalysisContext) -> AgentResult:
        """Execute the agent step and return a structured result."""
        ...
