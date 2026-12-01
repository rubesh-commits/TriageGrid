# TriageGrid

**Flood assessment and response planning console**

TriageGrid is a full-stack emergency-operations demo built with **React + Vite** and **FastAPI**. It combines a synthetic urban flood scenario, real openly licensed aerial photographs, object detection, georeferencing, routing, deterministic multi-agent analysis, and an operational dashboard.

It is designed as a competition/demo application: clear, reproducible, and runnable locally or as a single Docker container.

> **Important:** the scenario, zone boundaries, pose metadata, and satellite before/after tiles are synthetic or illustrative. The overlaid damage grades are precomputed fixtures, not live model outputs. See [Data honesty and limitations](#data-honesty-and-limitations).

---

## Features

### Operations dashboard

- Seven-page React interface:
  - Overview
  - UAV Viewer
  - Satellite Change
  - Georeferencing Lab
  - Agents
  - Response Plan
  - Data & Exports
- Operational status strip, ranked zones, maps, legends, dispatch tables, and export centre.
- Responsive layout with keyboard focus states and semantic landmarks.

### Deterministic five-agent pipeline

`POST /api/analysis/run` runs:

1. **Image Interpreter** — reads available detections and flood evidence.
2. **Damage Analyst** — assigns exposure/damage context from fixtures and live evidence.
3. **Spatial Reasoner** — connects detections, roads, facilities, and zones.
4. **Prioritiser** — scores zones using weighted damage, population, vulnerability, and isolation.
5. **Response Planner** — assigns units, checks needs, and computes routes.

The pipeline is deterministic for the bundled fixtures and weights.

### UAV media and detection

- Five bundled real aerial flood photographs from openly licensed sources.
- Web-sized WebP frames under `app/data/frames_web/`.
- YOLOX-Nano ONNX inference for `person` and `vehicle` classes.
- Classical CV flooded-area segmentation.
- Annotated MP4 video generated from the bundled frames.
- Honest detector status: `onnx_loaded: true` only when `onnxruntime` and the model load successfully.

### Satellite change

- Synthetic pre-event and post-event tiles aligned to the scenario bounding box.
- Real pixel-wise image differencing at runtime.
- Before/after slider, transparent change overlay, per-zone statistics, and GeoJSON export.
- Clearly labelled as **illustrative, simulated satellite imagery**.

### Geospatial tools

- Pixel-to-ground georeferencing from UAV pose and camera intrinsics.
- NMEA GGA/RMC sentence parsing for GPS, NavIC, and multi-GNSS modes.
- Georeferencing accuracy evaluation against a seeded ground-truth fixture.
- Shortest passable route computation by vehicle type.
- Optional Google Places facility lookup, disabled unless `GOOGLE_MAPS_API_KEY` is set.

### Exports

- Detections as GeoJSON and CSV.
- Satellite change blocks as GeoJSON.
- Annotated UAV MP4.
- OpenAPI JSON at `/api/openapi.json`.

---

## Architecture

```text
TriageGrid/
├── app/                    FastAPI backend
│   ├── api/routes.py       REST endpoints
│   ├── agents/             Five-agent analysis pipeline
│   ├── core/               Detection, scoring, routing, georeferencing, satellite logic
│   ├── data/               Scenario fixtures, imagery, video, and model inputs
│   ├── models/             yolox_nano.onnx
│   ├── config.py           Environment-driven settings
│   ├── main.py             App factory, middleware, static SPA serving
│   └── security.py         Rate limiting, body limits, security headers
├── web/                    React + Vite frontend
│   ├── src/pages/          Dashboard pages
│   ├── src/styles.css      Design system
│   └── vite.config.js      Dev proxy to the FastAPI backend
├── scripts/                Fixture and media generation
├── docs/                   Runtime notes and image attribution
├── Dockerfile              Multi-stage production image
└── requirements.txt        Python dependencies
```

In development, Vite serves the frontend on port `5173` and proxies `/api` and `/healthz` to FastAPI on port `8080`.

In production, FastAPI serves the built SPA from `web/dist`, so the whole app can run from one process and one URL.

---

## Quick start

### Prerequisites

- **Python 3.12** recommended  
  `onnxruntime` has Python 3.12 wheels and is required for live YOLOX inference. Python 3.15 currently falls back to classical CV only.
- **Node.js 20+** and npm
- Optional: Docker

### 1. Set up the backend

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Start the API:

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8080
```

Check it:

```bash
curl http://127.0.0.1:8080/healthz
```

Expected:

```json
{"status":"ok"}
```

### 2. Set up the frontend

In a second terminal:

```bash
cd web
npm ci
npm run dev
```

Open:

```text
http://localhost:5173
```

The Vite dev server proxies API requests to the backend at `http://127.0.0.1:8080`.

### 3. Run as one production-style service

```bash
cd web
npm ci
npm run build
cd ..

uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8080}
```

Open:

```text
http://localhost:8080
```

FastAPI serves the React build and all API routes from the same origin.

### 4. Run with Docker

```bash
docker build -t triagegrid .
docker run --rm -p 8080:8080 triagegrid
```

Then open `http://localhost:8080`.

The Docker image uses Python 3.12 and builds the frontend automatically.

---

## Configuration

Copy the example environment file if you need overrides:

```bash
cp .env.example .env
```

| Variable | Default | Purpose |
|---|---:|---|
| `PORT` | `8080` | Port used by the production/Docker server |
| `ALLOWED_ORIGINS` | empty | Comma-separated CORS origins when frontend and backend are split |
| `RATE_LIMIT_PER_MINUTE` | `60` | Simple in-process request rate limit |
| `ENABLE_LLM_NARRATION` | `false` | Reserved configuration flag; no LLM calls are made by default |
| `LLM_API_KEY` | empty | Reserved for optional narration integrations |
| `GOOGLE_MAPS_API_KEY` | empty | Enables the optional Google Places facility lookup |

Without a Google key, `GET /api/google/facilities` returns `status: "disabled"` with the bundled illustrative facilities. No Google API calls are made at startup or during tests.

Priority weights are defined in `app/config.py` and must sum to `1.0`:

```text
damage 0.35 + population 0.30 + vulnerability 0.15 + isolation 0.20
```

---

## API overview

Base URL in local development: `http://127.0.0.1:8080`

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/healthz` | Liveness check |
| `GET` | `/api/openapi.json` | OpenAPI schema |
| `GET` | `/api/scenario` | Scenario, zones, flight metadata, detections |
| `GET` | `/api/roads` | Road network GeoJSON |
| `GET` | `/api/facilities` | Bundled facilities |
| `GET` | `/api/resources` | Response bases and units |
| `GET` | `/api/google/facilities` | Optional Google Places lookup or disabled fallback |
| `GET` | `/api/frames/{frame_id}` | UAV frame image, preferably WebP |
| `GET` | `/api/media/annotated_video` | Annotated UAV MP4 |
| `GET` | `/api/satellite` | Satellite change statistics and zone exposure |
| `GET` | `/api/satellite/before` | Pre-event synthetic tile |
| `GET` | `/api/satellite/after` | Post-event synthetic tile |
| `GET` | `/api/satellite/change.png` | Transparent change overlay |
| `GET` | `/api/satellite/change.geojson` | Downloadable change blocks |
| `POST` | `/api/georeference` | Pixel + UAV pose + camera to ground coordinates |
| `GET` | `/api/georeference/evaluation` | Accuracy evaluation by GNSS mode |
| `POST` | `/api/gnss/parse` | Parse NMEA GGA/RMC sentence |
| `POST` | `/api/route` | Shortest passable route for a vehicle type |
| `POST` | `/api/analysis/run` | Run the cached five-agent analysis |
| `GET` | `/api/export/detections.geojson` | Export detections as GeoJSON |
| `GET` | `/api/export/detections.csv` | Export detections as CSV |
| `GET` | `/api/detect?frame_id={frame_id}` | Run detection on a bundled frame |
| `GET` | `/api/detect/{frame_id}` | Path-style alias for detection |

Examples:

```bash
curl http://127.0.0.1:8080/api/scenario

curl -X POST http://127.0.0.1:8080/api/analysis/run

curl "http://127.0.0.1:8080/api/detect?frame_id=uav-f-0001"

curl -X POST http://127.0.0.1:8080/api/georeference \
  -H 'Content-Type: application/json' \
  -d '{
    "uav": {"lat": 12.98, "lon": 80.22, "height_m": 80, "heading_deg": 0, "pitch_deg": 90},
    "camera": {"fx": 1400, "fy": 1400, "cx": 960, "cy": 540},
    "pixel": {"u": 960, "v": 400}
  }'
```

---

## Tests and checks

Run all backend checks from the repository root:

```bash
source .venv/bin/activate
ruff check .
ruff format --check .
pytest -q
```

Build the frontend:

```bash
cd web
npm run build
```

Regenerate deterministic fixtures and derived media only when intentionally changing the demo data:

```bash
python scripts/generate_fixtures.py
python scripts/build_media.py
```

These scripts write into `app/data/`, so review the resulting diff before committing changes.

---

## Deployment notes

### Recommended for the competition: Vercel

Vercel is a good single-URL option because it supports Python/FastAPI and can also serve the built frontend. Use Python 3.12, install `requirements.txt`, build `web/dist`, and start:

```bash
uvicorn app.main:app --host 0.0.0.0 --port $PORT
```

Set `ALLOWED_ORIGINS` only if you split frontend and backend across different domains.

For serverless hosting, expect in-memory state such as the analysis cache and loaded detector to reset on cold starts. The app reloads fixtures and recreates the detector automatically. A function timeout of at least 60 seconds is recommended for analysis and detection routes.

### Other platforms

- **Render / Railway:** excellent for a long-lived FastAPI process and a simple Docker or Python deployment.
- **Fly.io:** good if you want to deploy the included Dockerfile with more infrastructure control.
- **Netlify:** suitable for the static React build only; the FastAPI backend would need to be hosted separately.

See [docs/runtime-notes.md](docs/runtime-notes.md) for ONNX, Google integration, and satellite adapter details.

---

## Data honesty and limitations

TriageGrid is a demonstration, not an operational emergency system.

- The flood scenario, zones, population values, flight poses, timestamps, and ground truth are synthetic.
- The UAV photographs are real and openly licensed, but their flight metadata is simulated and not the photographs’ original geolocation.
- The satellite tiles are synthetic illustrations. Change detection is real image differencing, but it operates on those synthetic tiles.
- Building and road damage grades are precomputed fixtures. Live detections currently cover `person`, `vehicle`, and `flooded_area` only.
- Fixture boxes are illustrative scenario overlays and are not guaranteed to align with objects in the photographs.
- The map uses OpenStreetMap tiles, so the app is **not offline-first**.
- Rate limiting and security headers are demo safeguards, not a complete production security posture.
- There is no user authentication or persistent database.

---

## Attribution

- Project code: MIT License — see [LICENSE](LICENSE).
- Aerial image sources and licences: [docs/image-sources.md](docs/image-sources.md).
- Object detection model: `yolox_nano.onnx` from the YOLOX project, Apache-2.0.
- Map data: © OpenStreetMap contributors.
- Third-party libraries remain under their own licences.

---

## Repository

Put this `README.md` at the repository root on GitHub. A simple first publish flow is:

```text
1. Add README.md to the repository root.
2. Commit the README with your normal Git workflow.
3. Push to your GitHub remote.
```

No other project files are required for GitHub to render this page.

---

## Deliverables Map

For a complete requirement-by-requirement traceability table, see [docs/problem-statement-alignment.md](docs/problem-statement-alignment.md).

**How to demo each deliverable:**
1. **Overview** (`/`): Operations brief, ranked zones, road-status map with legend.
2. **UAV Viewer**: Real aerial WebP frames (`/api/frames/{frame_id}`), live detector/CV overlays (`/api/detect/{frame_id}`), and annotated MP4 (`/api/media/annotated_video`).
3. **Satellite Change**: Before/after slider (`/api/satellite/before`, `/api/satellite/after`), live change overlay (`/api/satellite/change.png`), and GeoJSON export (`/api/satellite/change.geojson`).
4. **Georeferencing Lab**: Live pixel-to-ground calculator (`/api/georeference`), NMEA 0183 parser (`/api/gnss/parse`), and per-mode accuracy vs 10 m target (`/api/georeference/evaluation`).
5. **Agents**: Five-agent deterministic execution trace (`/api/analysis/run`).
6. **Response Plan**: Priority ranking, shortest-time dispatch routes (`/api/route`), and unmet needs.
7. **Data & Exports**: GeoJSON and CSV detection downloads (`/api/export/detections.geojson`, `/api/export/detections.csv`).
