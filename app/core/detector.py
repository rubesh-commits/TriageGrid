"""ONNX object detector (YOLOX-Nano) and classical CV flooded-area segmentation."""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

try:
    import onnxruntime as ort
except ImportError:  # pragma: no cover - e.g. Python 3.15 without cp315 wheel
    ort = None  # type: ignore[assignment]

MODEL_PATH = Path(__file__).resolve().parent.parent / "models" / "yolox_nano.onnx"
FRAMES_DIR = Path(__file__).resolve().parent.parent / "data" / "frames"

# COCO class ID -> ResQNet object_class
COCO_TO_RESQNET: dict[int, str] = {
    0: "person",
    2: "vehicle",  # car
    3: "vehicle",  # motorcycle
    5: "vehicle",  # bus
    7: "vehicle",  # truck
    8: "vehicle",  # boat
}


def letterbox(image: Image.Image, target_size: tuple[int, int] = (416, 416)) -> tuple[np.ndarray, float]:
    """Resize image with unchanged aspect ratio using padding (114) for YOLOX."""
    iw, ih = image.size
    tw, th = target_size
    ratio = min(tw / iw, th / ih)
    nw, nh = int(iw * ratio), int(ih * ratio)

    resized = image.resize((nw, nh), Image.Resampling.BILINEAR)
    padded = Image.new("RGB", (tw, th), (114, 114, 114))
    padded.paste(resized, (0, 0))

    arr = np.asarray(padded, dtype=np.float32)
    # RGB -> BGR, HWC -> CHW, add batch dim
    arr = arr[:, :, ::-1].transpose(2, 0, 1)[None, ...]
    return np.ascontiguousarray(arr), ratio


def nms(boxes: np.ndarray, scores: np.ndarray, iou_thresh: float = 0.45) -> list[int]:
    """Pure NumPy Non-Maximum Suppression."""
    if len(boxes) == 0:
        return []
    x1, y1, x2, y2 = boxes[:, 0], boxes[:, 1], boxes[:, 2], boxes[:, 3]
    areas = np.maximum(0.0, x2 - x1) * np.maximum(0.0, y2 - y1)
    order = scores.argsort()[::-1]

    keep: list[int] = []
    while order.size > 0:
        i = int(order[0])
        keep.append(i)
        if order.size == 1:
            break
        xx1 = np.maximum(x1[i], x1[order[1:]])
        yy1 = np.maximum(y1[i], y1[order[1:]])
        xx2 = np.minimum(x2[i], x2[order[1:]])
        yy2 = np.minimum(y2[i], y2[order[1:]])
        inter = np.maximum(0.0, xx2 - xx1) * np.maximum(0.0, yy2 - yy1)
        iou = inter / (areas[i] + areas[order[1:]] - inter + 1e-6)
        inds = np.where(iou <= iou_thresh)[0]
        order = order[inds + 1]
    return keep


def decode_yolox_outputs(
    output: np.ndarray,
    ratio: float,
    input_size: tuple[int, int] = (416, 416),
    conf_thresh: float = 0.35,
    nms_thresh: float = 0.45,
) -> list[dict[str, Any]]:
    """Decode raw YOLOX ONNX output (1, N, 85) into ResQNet detection dicts."""
    preds = output[0]
    grids = []
    expanded_strides = []
    for stride in (8, 16, 32):
        hsize, wsize = input_size[0] // stride, input_size[1] // stride
        yv, xv = np.meshgrid(np.arange(hsize), np.arange(wsize), indexing="ij")
        grid = np.stack((xv, yv), 2).reshape(1, -1, 2)
        grids.append(grid)
        expanded_strides.append(np.full((*grid.shape[:2], 1), stride))

    grids_cat = np.concatenate(grids, axis=1)[0]
    strides_cat = np.concatenate(expanded_strides, axis=1)[0]

    xy = (preds[:, :2] + grids_cat) * strides_cat
    wh = np.exp(preds[:, 2:4]) * strides_cat
    obj_conf = preds[:, 4:5]
    cls_scores = preds[:, 5:]

    cls_ids = np.argmax(cls_scores, axis=1)
    cls_conf = cls_scores[np.arange(len(cls_scores)), cls_ids] * obj_conf[:, 0]

    mask = cls_conf >= conf_thresh
    if not np.any(mask):
        return []

    xy = xy[mask] / ratio
    wh = wh[mask] / ratio
    cls_ids = cls_ids[mask]
    cls_conf = cls_conf[mask]

    x1 = xy[:, 0] - wh[:, 0] / 2.0
    y1 = xy[:, 1] - wh[:, 1] / 2.0
    x2 = xy[:, 0] + wh[:, 0] / 2.0
    y2 = xy[:, 1] + wh[:, 1] / 2.0
    boxes = np.stack([x1, y1, x2, y2], axis=1)

    keep = nms(boxes, cls_conf, iou_thresh=nms_thresh)
    results: list[dict[str, Any]] = []
    for idx in keep:
        cid = int(cls_ids[idx])
        if cid not in COCO_TO_RESQNET:
            continue
        bx1, by1, bx2, by2 = boxes[idx]
        results.append(
            {
                "object_class": COCO_TO_RESQNET[cid],
                "confidence": round(float(cls_conf[idx]), 3),
                "bbox": [round(float(bx1), 1), round(float(by1), 1), round(float(bx2 - bx1), 1), round(float(by2 - by1), 1)],
                "method": "yolox_nano_onnx",
            }
        )
    return results


def extract_flooded_regions(image: Image.Image) -> list[dict[str, Any]]:
    """Classical CV flooded-area extraction via colour/saturation thresholding."""
    iw, ih = image.size
    small = image.resize((32, 18), Image.Resampling.BILINEAR)
    arr = np.asarray(small, dtype=np.float32)
    r, g, b = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]
    # Water/flood heuristic: blue-green dominant or low-brightness muddy water
    water_mask = ((b > r + 8.0) & (g >= r)) | ((r < 95.0) & (g < 105.0) & (b < 110.0) & (np.abs(r - g) < 18.0))

    if not np.any(water_mask):
        return []

    ys, xs = np.where(water_mask)
    x1 = float(xs.min()) / 32.0 * iw
    y1 = float(ys.min()) / 18.0 * ih
    x2 = float(xs.max() + 1) / 32.0 * iw
    y2 = float(ys.max() + 1) / 18.0 * ih
    coverage = float(np.mean(water_mask))
    if coverage < 0.05:
        return []

    return [
        {
            "object_class": "flooded_area",
            "confidence": round(min(0.95, 0.5 + coverage), 3),
            "bbox": [round(x1, 1), round(y1, 1), round(x2 - x1, 1), round(y2 - y1, 1)],
            "method": "classical_cv",
        }
    ]


class Detector:
    """Stateless ONNX object detector loaded once at startup."""

    def __init__(self, model_path: Path = MODEL_PATH) -> None:
        self.model_path = model_path
        self.session = None
        self.input_name = ""
        if ort is not None and model_path.is_file():
            self.session = ort.InferenceSession(str(model_path), providers=["CPUExecutionProvider"])
            self.input_name = self.session.get_inputs()[0].name

    @property
    def is_loaded(self) -> bool:
        return self.session is not None

    def detect_image(self, image: Image.Image) -> dict[str, Any]:
        """Run object detection + classical CV flood extraction on a PIL Image."""
        t0 = time.perf_counter()
        detections: list[dict[str, Any]] = []
        if self.session is not None:
            blob, ratio = letterbox(image, (416, 416))
            outputs = self.session.run(None, {self.input_name: blob})
            detections.extend(decode_yolox_outputs(outputs[0], ratio))

        detections.extend(extract_flooded_regions(image))
        latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        return {
            "onnx_loaded": self.is_loaded,
            "model": "yolox_nano.onnx (Apache-2.0)",
            "classical_cv": "hsv_water_segmentation",
            "inference_ms": latency_ms,
            "count": len(detections),
            "detections": detections,
        }
