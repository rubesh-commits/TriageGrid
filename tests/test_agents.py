"""Tests for app/agents/."""

from app.agents.orchestrator import run_analysis
from app.core.loaders import load_all_data


def test_five_agent_trace_and_determinism():
    data = load_all_data()
    res1 = run_analysis(data)
    res2 = run_analysis(data)

    assert len(res1["trace"]) == 5
    expected_order = [
        "Image Interpreter",
        "Damage Analyst",
        "Spatial Reasoner",
        "Prioritiser",
        "Response Planner",
    ]
    assert [step["agent"] for step in res1["trace"]] == expected_order
    assert res1["ranked_zones"] == res2["ranked_zones"]

    real_ids = {f.properties.id for f in data.detections.features}
    for eid in res1["trace"][0]["evidence_ids"]:
        assert eid in real_ids


def test_live_evidence_does_not_overwrite_fixture_damage_and_is_georeferenced():
    data = load_all_data()
    res = run_analysis(data)
    zone_damage = res["zone_damage"]

    for zd in zone_damage.values():
        assert zd["damage_grade_source"] == "precomputed_fixture"
        assert "live_evidence_counts" in zd
        assert "live_flood_coverage" in zd

    # Verify live detections are georeferenced to multiple zones, not hardcoded to zone-01
    live_zones = {
        d["zone_id"] for d in res["trace"][0]["outputs"].get("by_source", {}) if False
    }
    # Check directly via ImageInterpreterAgent
    from app.agents.base import AnalysisContext
    from app.agents.image_interpreter import ImageInterpreterAgent
    from app.config import settings

    ctx = AnalysisContext(data=data, weights=settings.scoring_weights)
    ImageInterpreterAgent().run(ctx)
    live_dets = [d for d in ctx.georeferenced_detections if d["source"] == "uav_live"]
    assert len(live_dets) > 0
    live_zones = {d["zone_id"] for d in live_dets}
    assert len(live_zones) >= 2, (
        f"Expected live detections across multiple zones, got {live_zones}"
    )


def test_live_flood_coverage_updates_prioritiser_exposure():
    from app.agents.base import AnalysisContext
    from app.agents.prioritiser import PrioritiserAgent
    from app.config import settings

    data = load_all_data()
    ctx = AnalysisContext(data=data, weights=settings.scoring_weights)
    ctx.zone_damage = {
        z.id: {
            "mean_damage": 0.2,
            "live_flood_coverage": 0.95 if z.id == "zone-05" else 0.0,
            "evidence_ids": [],
        }
        for z in data.scenario.zones
    }
    ctx.zone_spatial = {
        z.id: {"facility_count": 1, "accessibility": 0.8} for z in data.scenario.zones
    }
    PrioritiserAgent().run(ctx)
    z5 = next(z for z in ctx.ranked_zones if z["zone_id"] == "zone-05")
    assert z5["observed_flood_share"] == 0.95
