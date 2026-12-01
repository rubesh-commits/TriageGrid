# Runtime Notes & Adapter Boundaries

## 1. Local ONNX Runtime Limitation (Python 3.15 vs Python 3.12 / Docker)

- `app/core/detector.py` loads `app/models/yolox_nano.onnx` once at startup via `onnxruntime.InferenceSession(..., providers=["CPUExecutionProvider"])`.
- On **Python 3.15** hosts, `onnxruntime` does not yet publish a `cp315` wheel on PyPI. When `onnxruntime` is unavailable, `Detector.is_loaded` is `False` (`onnx_loaded: false` in `/api/detect` responses), and the pipeline gracefully falls back to classical CV flood-area segmentation (`app/core/water.py`).
- **Python 3.12** or the **Docker** image (`python:3.12-slim` in `Dockerfile`) is required for live `yolox_nano.onnx` CPU inference.

## 2. Optional Google Geospatial Integration

- `app/core/google_geo.py` (`GoogleGeoClient`) is strictly opt-in via `GOOGLE_MAPS_API_KEY` and `GET /api/google/facilities`.
- No Google API calls are made during app startup or tests.
- When `GOOGLE_MAPS_API_KEY` is unset, `GET /api/google/facilities` returns `status: "disabled"`, `fallback: true`, and the illustrative synthetic fixtures.

## 3. Satellite Imagery Adapter Boundary

- `app/core/satellite.py` computes real pixel-wise RGB/water differencing between `before.png` and `after.png` aligned to `scenario.bbox` and `scenario.zones`.
- The bundled rasters are synthetic fixtures (`scripts/build_media.py`). To swap in a real optical/SAR source later, replace `BEFORE_PATH` / `AFTER_PATH` with georeferenced GeoTIFF/PNG tiles matching `scenario.bbox` while keeping the `detect_satellite_change()` interface unchanged.
