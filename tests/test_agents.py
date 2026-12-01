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
