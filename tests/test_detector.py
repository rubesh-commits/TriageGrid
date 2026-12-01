"""Tests for app/core/detector.py and GET /api/detect/{frame_id}."""

import numpy as np
from fastapi.testclient import TestClient
from PIL import Image

from app.core.detector import (
    FRAMES_DIR,
    Detector,
    decode_yolox_outputs,
    extract_flooded_regions,
    letterbox,
)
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


def test_letterbox_centered_padding_offsets():
    img = Image.new("RGB", (800, 400), (200, 180, 160))
    arr, ratio, (pad_x, pad_y) = letterbox(img, (416, 416))
    assert arr.shape == (1, 3, 416, 416)
    assert abs(ratio - 416.0 / 800.0) < 1e-6
    assert pad_x == 0
    assert pad_y == 104


def test_decode_yolox_outputs_unpads_coordinates():
    # Stride 8 -> 52x52=2704, Stride 16 -> 26x26=676, Stride 32 -> 13x13=169 => 3549
    preds = np.zeros((1, 3549, 85), dtype=np.float32)
    # Place a person (class 0) at stride-8 grid cell (26, 26) -> model center (208, 208)
    idx = 26 * 52 + 26
    preds[0, idx, 0] = 0.0
    preds[0, idx, 1] = 0.0
    preds[0, idx, 2] = np.log(40.0 / 8.0)  # w = 40 in model space
    preds[0, idx, 3] = np.log(60.0 / 8.0)  # h = 60 in model space
    preds[0, idx, 4] = 0.95  # obj_conf
    preds[0, idx, 5] = 0.95  # class 0 (person)

    dets = decode_yolox_outputs(preds, ratio=0.5, pad=(0, 104), input_size=(416, 416))
    assert len(dets) == 1
    d = dets[0]
    assert d["object_class"] == "person"
    # Model center (208, 208) -> unpadded (208, 104) -> /0.5 => (416, 208)
    bx, by, bw, bh = d["bbox"]
    assert abs((bx + bw / 2.0) - 416.0) < 1e-3
    assert abs((by + bh / 2.0) - 208.0) < 1e-3


def test_extract_flooded_regions_localized_patch():
    # Dry sandy/green background (400x400) with one small 60x60 blue water patch
    arr = np.full((400, 400, 3), [180, 170, 120], dtype=np.uint8)
    arr[120:180, 100:160] = [40, 110, 190]
    img = Image.fromarray(arr, mode="RGB")

    boxes = extract_flooded_regions(img)
    assert len(boxes) >= 1
    _bx, _by, bw, bh = boxes[0]["bbox"]
    # Must be localized, not a near-full-frame box
    assert bw < 150.0 and bh < 150.0
    assert boxes[0]["method"] == "classical_cv"
