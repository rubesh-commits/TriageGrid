"""Tests for app/core/detector.py and GET /api/detect/{frame_id}."""

from fastapi.testclient import TestClient

from app.core.detector import FRAMES_DIR, Detector
from app.main import create_app


def test_detector_initialises():
    det = Detector()
    assert det.model_path.name == "yolox_nano.onnx"


def test_detect_endpoint_schema_and_determinism():
    with TestClient(create_app()) as client:
        r1 = client.get("/api/detect/uav-f-0001")
        r2 = client.get("/api/detect/uav-f-0001")
        assert r1.status_code == 200
        j1 = r1.json()
        j2 = r2.json()

        assert j1["frame_id"] == "uav-f-0001"
        assert j1["pose_status"] == "simulated"
        assert "inference_ms" in j1
        assert j1["detections"] == j2["detections"]
        for d in j1["detections"]:
            assert d["object_class"] in {"person", "vehicle", "flooded_area"}
            assert len(d["bbox"]) == 4
            assert "lat" in d and "lon" in d


def test_detect_unknown_frame_returns_404():
    assert (FRAMES_DIR / "uav-f-0001.jpg").is_file()
    with TestClient(create_app()) as client:
        resp = client.get("/api/detect/nonexistent-frame")
        assert resp.status_code == 404
