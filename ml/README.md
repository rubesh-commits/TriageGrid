# Offline ML Detection & Edge Deployment Reference

> **Note:** ResQNet runs `yolox_nano.onnx` (Apache-2.0) live on CPU for `person` and `vehicle` detections, plus classical CV segmentation for `flooded_area`. Building damage grading (`none`, `minor`, `major`, `destroyed`) remains precomputed fixtures in `app/data/detections.geojson`.

## Reference Training Procedure

1. **Object Detection (UAV — `person`, `vehicle`):** Fine-tune a compact detector (e.g., YOLOX-Nano/Tiny) on **VisDrone** (which covers `person` and `vehicle` classes).
2. **Post-Disaster UAV Segmentation / Damage (`building`, `flooded_area`, `road_damage`):** Fine-tune on post-disaster UAV datasets such as **FloodNet** or **RescueNet** (after verifying their class label lists).
3. **Building Damage Classification (Satellite-only):** Fine-tune a building damage classifier on **xBD / xView2** (satellite-only) with four grades: `none`, `minor`, `major`, `destroyed`.
4. **Output Schema:** Export detections to the GeoJSON `FeatureCollection` schema documented in Section 8 of the root `README.md`.

## Edge Deployment Path (Jetson / Embedded Linux)

1. Export the trained PyTorch model to **ONNX** (`opset=17`, dynamic or fixed batch).
2. On the target Jetson-class board, build a **TensorRT** engine with `trtexec --onnx=model.onnx --fp16` (or `--int8` with calibration).
3. Feed the per-frame bounding boxes and UAV GNSS/IMU metadata into the stateless vectorised georeferencing stage (`app/core/georeference.py:georeference_batch`).

*Embedded GPU execution has not been benchmarked in this submission; CPU throughput for the georeferencing stage is measured via `scripts/benchmark_edge.py`.*
