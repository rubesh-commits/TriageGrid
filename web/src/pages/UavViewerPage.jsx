import React, { useEffect, useMemo, useRef, useState } from "react";
import { fetchJson } from "../api";

const LIVE_COLORS = {
  person: "#f59e0b",
  vehicle: "#38bdf8",
  flooded_area: "#3b82f6",
  building: "#a855f7",
  road_damage: "#ef4444",
};

function damageColor(level) {
  if (level === "destroyed" || level === "major") return "#ef4444";
  if (level === "minor") return "#f59e0b";
  return "#22c55e";
}

export default function UavViewerPage({ scenarioData }) {
  const allFrames = scenarioData?.flight_metadata || [];
  const frames = useMemo(() => {
    const withImage = allFrames.filter((f) => f.image_available !== false);
    return withImage.length > 0 ? withImage : allFrames;
  }, [allFrames]);
  const detections = scenarioData?.detections?.features || [];

  const [index, setIndex] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [showFixture, setShowFixture] = useState(true);
  const [showLive, setShowLive] = useState(true);
  const [live, setLive] = useState(null);
  const [liveError, setLiveError] = useState("");
  const requestRef = useRef(0);

  const currentFrame = frames[index];
  const frameDetections = useMemo(
    () =>
      currentFrame
        ? detections.filter((d) => d.properties.frame_id === currentFrame.frame_id)
        : [],
    [detections, currentFrame]
  );

  useEffect(() => {
    if (!playing) return undefined;
    const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const interval = setInterval(() => {
      setIndex((prev) => (prev + 1) % Math.max(1, frames.length));
    }, reducedMotion ? 2500 : 1200);
    return () => clearInterval(interval);
  }, [playing, frames.length]);

  useEffect(() => {
    if (!currentFrame || currentFrame.image_available === false) {
      setLive(null);
      return undefined;
    }
    const requestId = requestRef.current + 1;
    requestRef.current = requestId;
    setLiveError("");
    setLive(null);
    fetchJson(`/api/detect/${currentFrame.frame_id}`)
      .then((data) => {
        if (requestRef.current === requestId) setLive(data);
      })
      .catch((err) => {
        if (requestRef.current === requestId) setLiveError(err.message);
      });
    return () => {
      requestRef.current += 1;
    };
  }, [currentFrame]);

  const imageWidth = live?.image_width || currentFrame?.image_width || 1920;
  const imageHeight = live?.image_height || currentFrame?.image_height || 1080;
  const fixtureScaleX = imageWidth / (currentFrame?.image_width || imageWidth);
  const fixtureScaleY = imageHeight / (currentFrame?.image_height || imageHeight);
  const labelSize = Math.max(imageWidth, imageHeight) / 55;
  const liveDetections = live?.detections || [];

  if (!currentFrame) {
    return <p>No UAV frames available.</p>;
  }

  return (
    <section aria-labelledby="uav-heading">
      <h2 id="uav-heading">UAV Viewer</h2>

      <div className="card">
        <div className="controls-row">
          <button
            type="button"
            className="btn-secondary"
            onClick={() => setIndex((prev) => (prev - 1 + frames.length) % frames.length)}
          >
            Previous Frame
          </button>
          <button
            type="button"
            className="btn-primary"
            onClick={() => setPlaying((p) => !p)}
          >
            {playing ? "Pause" : "Play"}
          </button>
          <button
            type="button"
            className="btn-secondary"
            onClick={() => setIndex((prev) => (prev + 1) % frames.length)}
          >
            Next Frame
          </button>
          <label>
            Frame
            <select value={index} onChange={(e) => setIndex(Number(e.target.value))}>
              {frames.map((f, i) => (
                <option key={f.frame_id} value={i}>
                  {i + 1}. {f.frame_id} ({f.timestamp})
                </option>
              ))}
            </select>
          </label>
        </div>
        <div className="controls-row" role="group" aria-label="Overlay toggles">
          <label>
            <input
              type="checkbox"
              checked={showFixture}
              onChange={(e) => setShowFixture(e.target.checked)}
            />
            Precomputed damage boxes
          </label>
          <label>
            <input
              type="checkbox"
              checked={showLive}
              onChange={(e) => setShowLive(e.target.checked)}
            />
            Live detector boxes
          </label>
        </div>

        <div className="uav-frame">
          <img
            src={`/api/frames/${currentFrame.frame_id}`}
            alt={`UAV frame ${currentFrame.frame_id} captured ${currentFrame.timestamp}`}
          />
          <svg
            className="uav-overlay"
            viewBox={`0 0 ${imageWidth} ${imageHeight}`}
            preserveAspectRatio="none"
            role="img"
            aria-label={`Detection boxes for ${currentFrame.frame_id}: ${frameDetections.length} precomputed, ${liveDetections.length} live`}
          >
            {showFixture && (
              <g transform={`scale(${fixtureScaleX} ${fixtureScaleY})`}>
                {frameDetections.map((d) => {
                  const [bx, by, bw, bh] = d.properties.bbox;
                  const color = damageColor(d.properties.damage_level);
                  const fixtureLabel = labelSize / Math.max(fixtureScaleX, fixtureScaleY);
                  return (
                    <g key={d.properties.id}>
                      <rect
                        x={bx}
                        y={by}
                        width={bw}
                        height={bh}
                        fill="none"
                        stroke={color}
                        strokeWidth="2"
                        vectorEffect="non-scaling-stroke"
                      />
                      <text
                        x={bx + 4}
                        y={Math.max(by - 4, fixtureLabel)}
                        fill={color}
                        fontSize={fixtureLabel}
                        style={{
                          paintOrder: "stroke",
                          stroke: "#0f172a",
                          strokeWidth: fixtureLabel / 6,
                        }}
                      >
                        {d.properties.object_class} ({d.properties.damage_level})
                      </text>
                    </g>
                  );
                })}
              </g>
            )}
            {showLive &&
              liveDetections.map((d, i) => {
                const [bx, by, bw, bh] = d.bbox;
                const color = LIVE_COLORS[d.object_class] || "#e2e8f0";
                return (
                  <g key={`live-${i}`}>
                    <rect
                      x={bx}
                      y={by}
                      width={bw}
                      height={bh}
                      fill="none"
                      stroke={color}
                      strokeWidth="2"
                      strokeDasharray="6 4"
                      vectorEffect="non-scaling-stroke"
                    />
                    <text
                      x={bx + 4}
                      y={Math.max(by - 4, labelSize)}
                      fill={color}
                      fontSize={labelSize}
                      style={{ paintOrder: "stroke", stroke: "#0f172a", strokeWidth: labelSize / 6 }}
                    >
                      {d.object_class} {Math.round(d.confidence * 100)}%
                    </text>
                  </g>
                );
              })}
          </svg>
          {currentFrame.image_available === false && (
            <p className="badge badge-warn">No bundled image for this frame (metadata only).</p>
          )}
        </div>

        <p className="muted">
          Frame {index + 1} / {frames.length}: <strong>{currentFrame.frame_id}</strong> ·{" "}
          {currentFrame.timestamp} · pose source: {currentFrame.source || "simulated"}
        </p>
        {live && (
          <p aria-live="polite">
            Detector:{" "}
            <span className={`badge ${live.onnx_loaded ? "badge-ok" : "badge-warn"}`}>
              YOLOX-Nano {live.onnx_loaded ? "loaded" : "unavailable — classical CV only"}
            </span>{" "}
            <span className="muted">
              {live.count} object(s) in {live.inference_ms} ms · {live.image_width}×
              {live.image_height}
            </span>
          </p>
        )}
        {liveError && <p role="alert" className="badge badge-danger">{liveError}</p>}
      </div>

      <div className="card">
        <h3>Annotated UAV Video</h3>
        <p className="muted">
          MP4 rendered offline from the bundled real frames with the classical-CV flood mask.
          Frame poses are simulated.
        </p>
        <video className="uav-video" controls preload="metadata" poster={`/api/frames/${frames[0]?.frame_id}`}>
          <source src="/api/media/annotated_video" type="video/mp4" />
          Your browser does not support the video tag.
        </video>
        <p>
          <a className="btn-secondary" href="/api/media/annotated_video" download>
            Download annotated MP4
          </a>
        </p>
      </div>

      {liveDetections.length > 0 && (
        <div className="card">
          <h3>Live Detections in {currentFrame.frame_id}</h3>
          <table>
            <thead>
              <tr>
                <th>Class</th>
                <th>Confidence</th>
                <th>Method</th>
                <th>BBox (px)</th>
                <th>Coordinates</th>
              </tr>
            </thead>
            <tbody>
              {liveDetections.map((d, i) => (
                <tr key={`live-row-${i}`}>
                  <td>{d.object_class}</td>
                  <td>{Math.round(d.confidence * 100)}%</td>
                  <td>{d.method}</td>
                  <td>{d.bbox.map((v) => Math.round(v)).join(", ")}</td>
                  <td>
                    {typeof d.lat === "number" && typeof d.lon === "number"
                      ? `${d.lat.toFixed(5)}, ${d.lon.toFixed(5)}`
                      : "—"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <div className="card">
        <h3>Precomputed Damage Detections in {currentFrame.frame_id}</h3>
        {frameDetections.length === 0 ? (
          <p className="muted">No precomputed detections for this frame.</p>
        ) : (
          <table>
            <thead>
              <tr>
                <th>ID</th>
                <th>Class</th>
                <th>Damage</th>
                <th>Confidence</th>
                <th>BBox (px)</th>
                <th>Coordinates</th>
              </tr>
            </thead>
            <tbody>
              {frameDetections.map((d) => (
                <tr key={d.properties.id}>
                  <td>{d.properties.id}</td>
                  <td>{d.properties.object_class}</td>
                  <td>{d.properties.damage_level}</td>
                  <td>{d.properties.confidence}</td>
                  <td>{d.properties.bbox.join(", ")}</td>
                  <td>
                    {d.geometry.coordinates[1].toFixed(5)},{" "}
                    {d.geometry.coordinates[0].toFixed(5)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      <div className="card">
        <h3>Flight Frames ({frames.length} with imagery of {allFrames.length} metadata frames)</h3>
        <table>
          <thead>
            <tr>
              <th>Frame</th>
              <th>Timestamp</th>
              <th>Altitude (m)</th>
              <th>Heading</th>
              <th>Imagery</th>
            </tr>
          </thead>
          <tbody>
            {allFrames.map((f) => (
              <tr key={f.frame_id}>
                <td>{f.frame_id}</td>
                <td>{f.timestamp}</td>
                <td>{f.uav?.height_m}</td>
                <td>{f.uav?.heading_deg}°</td>
                <td>{f.image_available ? "bundled" : "metadata only"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
