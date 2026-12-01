"""Tests for app/core/loaders.py."""

from pathlib import Path

import pytest

from app.core.loaders import load_all_data


def test_load_all_data_valid():
    data = load_all_data()
    assert len(data.scenario.zones) == 6
    assert len(data.detections.features) == 60
    assert data.road_graph.number_of_nodes() > 0


def test_load_missing_dir_fails():
    with pytest.raises(FileNotFoundError):
        load_all_data(Path("/nonexistent/path/for/triagegrid"))


def test_generate_fixtures_uses_neutral_zone_names(tmp_path):
    from scripts.generate_fixtures import generate

    generate(seed=42, out_dir=tmp_path)
    data = load_all_data(tmp_path)
    names = [z.name for z in data.scenario.zones]
    assert names == ["Zone A", "Zone B", "Zone C", "Zone D", "Zone E", "Zone F"]
