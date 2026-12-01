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
