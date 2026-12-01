"""Tests for app/core/scoring.py."""

import pytest

from app.core.scoring import score_zones


def test_weights_must_sum_to_one():
    with pytest.raises(ValueError, match="sum to 1.0"):
        score_zones(
            [],
            weights={
                "damage": 0.5,
                "population_exposure": 0.5,
                "vulnerability": 0.5,
                "isolation": 0.0,
            },
        )


def test_scoring_bounded_and_monotonic():
    zones = [
        {
            "zone_id": "z1",
            "zone_name": "Low",
            "damage": 0.1,
            "raw_pop_exposure": 100.0,
            "raw_vulnerability": 0.0,
            "accessibility": 1.0,
            "evidence_ids": [],
        },
        {
            "zone_id": "z2",
            "zone_name": "High",
            "damage": 0.9,
            "raw_pop_exposure": 1000.0,
            "raw_vulnerability": 2.0,
            "accessibility": 0.2,
            "evidence_ids": ["d1"],
        },
    ]
    ranked = score_zones(zones)
    assert ranked[0]["zone_id"] == "z2"
    assert ranked[0]["rank"] == 1
    assert 0.0 <= ranked[0]["priority_score"] <= 1.0
    assert 0.0 <= ranked[1]["priority_score"] <= 1.0
    assert (
        abs(sum(ranked[0]["contributions"].values()) - ranked[0]["priority_score"])
        < 1e-3
    )
