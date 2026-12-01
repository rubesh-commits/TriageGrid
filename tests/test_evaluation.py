"""Tests for app/core/evaluation.py."""

from app.core.evaluation import evaluate_georeferencing
from app.core.loaders import load_all_data


def test_evaluation_deterministic_and_meets_target():
    data = load_all_data()
    res1 = evaluate_georeferencing(data.ground_truth, data.frames_by_id, seed=42)
    res2 = evaluate_georeferencing(data.ground_truth, data.frames_by_id, seed=42)

    assert res1.count == len(data.ground_truth)
    assert res1.mean_error_m == res2.mean_error_m
    assert res1.median_error_m <= res1.p90_error_m <= res1.max_error_m
    assert res1.rmse_m >= 0.0
    assert 0.0 <= res1.pct_under_10m <= 100.0
    assert res1.meets_target is True
    assert res1.mean_error_m < 10.0
