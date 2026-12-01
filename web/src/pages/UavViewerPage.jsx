import React, { useEffect, useState } from "react";
import { fetchJson } from "../api";

function formatFixtureLabel(d) {
  const cls = d.properties.object_class;
  const dmg = d.properties.damage_level;
  if ((cls === "building" || cls === "road_damage") && dmg && dmg !== "not_applicable") {
    return `${cls} (${dmg})`;
  }
  return cls;
}

function placeLabelsWithoutOverlap(items, frameW, frameH) {
  const placed = [];
  const labelH = Math.max(28, Math.round(frameH * 0.028));
  const charW = Math.max(12, Math.round(frameW * 0.0085));

  return items.map((item) => {
    const [bx, by] = item.bbox;
    const textW = Math.min(frameW - 16, item.label.length * charW + 18);
    let lx = Math.max(8, Math.min(bx, frameW - textW - 8));
    let ly = Math.max(labelH + 6, Math.min(by - 6, frameH - 8));

    for (let tries = 0; tries < 6; tries += 1) {
      const collides = placed.some(
        (p) => Math.abs(p.x - lx) < Math.min(p.w, textW) && Math.abs(p.y - ly) < labelH + 4
      );
      if (!collides) break;
      ly = Math.min(frameH - 8, ly + labelH + 6);
    }

    placed.push({ x: lx, y: ly, w: textW });
    return { ...item, lx, ly, textW, labelH };
  });
}

export default function UavViewerPage({ scenarioData }) {
  const frames = scenarioData?.flight_metadata || [];
  const fixtureDetections = scenarioData?.detections?.features || [];
  const [index, setIndex] = useState(0);
  const [showLive, setShowLive] = useState(true);
  const [showFixtures, setShowFixtures] = useState(false);
  const [liveResult, setLiveResult] = useState(null);
  const [liveError, setLiveError] = useState("");

  const currentFrame = frames[index];
  const frameFixtures = currentFrame
    ? fixtureDetections.filter((d) => d.properties.frame_id === currentFrame.frame_id)
    : [];

  useEffect(() => {
    setLiveResult(null);
    setLiveError("");
    if (!currentFrame || !currentFrame.image_available) return;
    fetchJson(`/api/detect/${currentFrame.frame_id}`)
      .then(setLiveResult)
      .catch((err) => setLiveError(err.message));
  }, [currentFrame]);

  if (!currentFrame) {
    return <p>No UAV frames available.</p>;
  }

  const fw = currentFrame.image_width || 1600;
  const fh = currentFrame.image_height || 1066;
  const sx = liveResult?.image_width ? fw / liveResult.image_width : 1;
  const sy = liveResult?.image_height ? fh / liveResult.image_height : 1;

  const liveItems = showLive
    ? (liveResult?.detections || []).map((d, idx) => ({
        key: `live-${idx}`,
        kind: "live",
        bbox: [d.bbox[0] * sx, d.bbox[1] * sy, d.bbox[2] * sx, d.bbox[3] * sy],
        label: `${d.object_class} ${Math.round(d.confidence * 100)}%`,
        color: d.object_class === "flooded_area" ? "#3b82f6" : "#10b981",
        dashed: false,
      }))
    : [];

  const fixtureItems = showFixtures
    ? frameFixtures.map((d) => ({
        key: d.properties.id,
        kind: "fixture",
        bbox: d.properties.bbox,
        label: formatFixtureLabel(d),
        color: "#f59e0b",
        dashed: true,
      }))
    : [];

  const overlayItems = placeLabelsWithoutOverlap([...liveItems, ...fixtureItems], fw, fh);
  const fontSize = Math.max(18, Math.round(fh * 0.019));
  const strokeW = Math.max(3, Math.round(fw * 0.0025));

  return (
    <section aria-labelledby="uav-heading">
      <div className="page-header">
        <h2 id="uav-heading">UAV Viewer</h2>
        <p>
          {currentFrame.image_available ? (
            <span className="badge badge-ok">Bundled real aerial photo</span>
          ) : (
            <span className="badge badge-neutral">Metadata-only frame (no image bundled)</span>
          )}{" "}
          {liveResult && (
            <span className={`badge ${liveResult.onnx_loaded ? "badge-ok" : "badge-warn"}`}>
              {liveResult.onnx_loaded
                ? "YOLOX-Nano active"
                : "YOLOX unavailable — classical CV fallback"}
            </span>
          )}
        </p>
      </div>

      <div className="card">
        <div className="controls-row">
          <button
            type="button"
            className="btn-secondary"
            onClick={() => setIndex((prev) => (prev - 1 + frames.length) % frames.length)}
          >
            Previous Frame
          </button>
          <select
            aria-label="Select UAV frame"
            value={index}
            onChange={(e) => setIndex(Number(e.target.value))}
          >
            {frames.map((f, i) => (
              <option key={f.frame_id} value={i}>
                {f.frame_id} {f.image_available ? "(photo)" : "(metadata only)"}
              </option>
            ))}
          </select>
          <button
            type="button"
            className="btn-secondary"
            onClick={() => setIndex((prev) => (prev + 1) % frames.length)}
          >
            Next Frame
          </button>
          <span className="mono">
            {currentFrame.timestamp} · {currentFrame.constellation} ({currentFrame.source})
          </span>
        </div>

        <div className="controls-row" role="group" aria-label="Detection overlay toggles">
          <label className="check-label">
            <input
              type="checkbox"
              checked={showLive}
              onChange={(e) => setShowLive(e.target.checked)}
            />
            Live detections ({liveResult?.count ?? 0})
          </label>
          <label className="check-label">
            <input
              type="checkbox"
              checked={showFixtures}
              onChange={(e) => setShowFixtures(e.target.checked)}
            />
            Illustrative fixture boxes (synthetic, not photo-aligned) ({frameFixtures.length})
          </label>
        </div>

        <div className="legend-row">
          <span className="legend-item">
            <span className="swatch" style={{ background: "#10b981" }} />
            Live object detection (person / vehicle)
          </span>
          <span className="legend-item">
            <span className="swatch" style={{ background: "#3b82f6" }} />
            Live classical CV flooded area
          </span>
          <span className="legend-item">
            <span className="swatch" style={{ background: "#f59e0b" }} />
            Illustrative fixture box (dotted, synthetic)
          </span>
        </div>

        {showFixtures && (
          <p className="badge badge-warn" style={{ marginBottom: "0.6rem" }}>
            Illustrative fixture boxes are synthetic scenario overlays and do not represent
            detections in this photograph.
          </p>
        )}

        {liveError && <p className="badge badge-danger">{liveError}</p>}

        {currentFrame.image_available ? (
          <div className="uav-frame">
            <img
              src={`/api/frames/${currentFrame.frame_id}`}
              alt={`UAV aerial frame ${currentFrame.frame_id}`}
            />
            <svg
              className="uav-overlay"
              viewBox={`0 0 ${fw} ${fh}`}
              preserveAspectRatio="none"
              aria-hidden="true"
            >
              {overlayItems.map((item) => {
                const [bx, by, bw, bh] = item.bbox;
                return (
                  <g key={item.key}>
                    <rect
                      x={bx}
                      y={by}
                      width={bw}
                      height={bh}
                      fill="none"
                      stroke={item.color}
                      strokeWidth={strokeW}
                      strokeDasharray={item.dashed ? "14 10" : undefined}
                    />
                    <rect
                      x={item.lx}
                      y={item.ly - item.labelH}
                      width={item.textW}
                      height={item.labelH + 6}
                      rx={4}
                      fill="rgba(20, 25, 29, 0.82)"
                    />
                    <text
                      x={item.lx + 8}
                      y={item.ly - 4}
                      fill="#ffffff"
                      fontSize={fontSize}
                      fontFamily="monospace"
                    >
                      {item.label}
                    </text>
                  </g>
                );
              })}
            </svg>
          </div>
        ) : (
          <div className="card" style={{ background: "var(--surface-alt)", marginBottom: 0 }}>
            <p style={{ margin: 0 }}>
              No photograph is bundled for <span className="mono">{currentFrame.frame_id}</span>.
              Simulated pose metadata and fixture records remain available in the table below.
            </p>
          </div>
        )}
      </div>

      <div className="split-eq">
        <div className="card">
          <h3>Annotated UAV Video</h3>
          <video className="uav-video" controls preload="metadata" aria-label="Annotated UAV video">
            <source src="/api/media/annotated_video" type="video/mp4" />
          </video>
        </div>

        <div className="card">
          <h3>Frame Detections ({currentFrame.frame_id})</h3>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Source</th>
                  <th>Class</th>
                  <th>Detail</th>
                  <th className="num">Conf.</th>
                  <th>Coordinates</th>
                </tr>
              </thead>
              <tbody>
                {(liveResult?.detections || []).map((d, i) => (
                  <tr key={`tbl-live-${i}`}>
                    <td>
                      <span className="badge badge-water">{d.method}</span>
                    </td>
                    <td className="mono">{d.object_class}</td>
                    <td>—</td>
                    <td className="num mono">{Math.round(d.confidence * 100)}%</td>
                    <td className="mono">
                      {d.lat}, {d.lon}
                    </td>
                  </tr>
                ))}
                {frameFixtures.map((d) => (
                  <tr key={d.properties.id}>
                    <td>
                      <span className="badge badge-neutral">fixture</span>
                    </td>
                    <td className="mono">{d.properties.object_class}</td>
                    <td className="mono">
                      {d.properties.damage_level === "not_applicable"
                        ? "—"
                        : d.properties.damage_level}
                    </td>
                    <td className="num mono">{Math.round(d.properties.confidence * 100)}%</td>
                    <td className="mono">
                      {d.geometry.coordinates[1].toFixed(5)},{" "}
                      {d.geometry.coordinates[0].toFixed(5)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </section>
  );
}
