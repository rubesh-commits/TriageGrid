"""Explainable zone priority scoring."""

from __future__ import annotations

from app.config import settings

DAMAGE_WEIGHTS: dict[str, float] = {
    "none": 0.0,
    "minor": 0.33,
    "major": 0.67,
    "destroyed": 1.0,
}


def score_zones(
    zone_inputs: list[dict],
    weights: dict[str, float] | None = None,
) -> list[dict]:
    """Compute bounded [0, 1] priority scores and factor contributions for each zone.

    Each item in zone_inputs should contain:
      - zone_id: str
      - zone_name: str
      - damage: float in [0, 1]
      - raw_pop_exposure: float >= 0
      - raw_vulnerability: float >= 0
      - accessibility: float in [0, 1]
      - evidence_ids: list[str]
    """
    w = weights if weights is not None else settings.scoring_weights
    weight_sum = sum(w.values())
    if abs(weight_sum - 1.0) > 1e-6:
        raise ValueError(f"Scoring weights must sum to 1.0, got {weight_sum:.6f}")

    max_pop = max((z["raw_pop_exposure"] for z in zone_inputs), default=0.0)
    max_vuln = max((z["raw_vulnerability"] for z in zone_inputs), default=0.0)

    scored: list[dict] = []
    for z in zone_inputs:
        f_damage = min(1.0, max(0.0, float(z["damage"])))
        f_pop = (z["raw_pop_exposure"] / max_pop) if max_pop > 0 else 0.0
        f_vuln = (z["raw_vulnerability"] / max_vuln) if max_vuln > 0 else 0.0
        f_iso = min(1.0, max(0.0, 1.0 - float(z["accessibility"])))

        factors = {
            "damage": round(f_damage, 4),
            "population_exposure": round(f_pop, 4),
            "vulnerability": round(f_vuln, 4),
            "isolation": round(f_iso, 4),
        }
        contributions = {
            "damage": round(w["damage"] * f_damage, 4),
            "population_exposure": round(w["population_exposure"] * f_pop, 4),
            "vulnerability": round(w["vulnerability"] * f_vuln, 4),
            "isolation": round(w["isolation"] * f_iso, 4),
        }
        priority = min(1.0, max(0.0, round(sum(contributions.values()), 4)))

        scored.append(
            {
                "zone_id": z["zone_id"],
                "zone_name": z["zone_name"],
                "priority_score": priority,
                "factors": factors,
                "contributions": contributions,
                "evidence_ids": z.get("evidence_ids", []),
            }
        )

    scored.sort(key=lambda item: item["priority_score"], reverse=True)
    for rank, item in enumerate(scored, start=1):
        item["rank"] = rank
    return scored
