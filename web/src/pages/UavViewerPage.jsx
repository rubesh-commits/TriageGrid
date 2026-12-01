import React, { useEffect, useRef, useState } from "react";

export default function UavViewerPage({ scenarioData }) {
  const frames = scenarioData?.flight_metadata || [];
  const detections = scenarioData?.detections?.features || [];
  const [index, setIndex] = useState(0);
  const [playing, setPlaying] = useState(false);
  const canvasRef = useRef(null);

  const currentFrame = frames[index];
  const frameDetections = currentFrame
    ? detections.filter((d) => d.properties.frame_id === currentFrame.frame_id)
    : [];

  useEffect(() => {
    if (!playing) return undefined;
    const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const interval = setInterval(() => {
      setIndex((prev) => (prev + 1) % Math.max(1, frames.length));
    }, reducedMotion ? 2500 : 1200);
    return () => clearInterval(interval);
  }, [playing, frames.length]);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas || !currentFrame) return;
    const ctx = canvas.getContext("2d");
    const w = canvas.width;
    const h = canvas.height;

    ctx.fillStyle = "#1e293b";
    ctx.fillRect(0, 0, w, h);

    // Draw synthetic aerial grid
    ctx.strokeStyle = "#334155";
    ctx.lineWidth = 1;
    for (let x = 0; x < w; x += 80) {
      ctx.beginPath();
      ctx.moveTo(x, 0);
      ctx.lineTo(x, h);
      ctx.stroke();
    }
    for (let y = 0; y < h; y += 80) {
      ctx.beginPath();
      ctx.moveTo(0, y);
      ctx.lineTo(w, y);
      ctx.stroke();
    }

    const scaleX = w / currentFrame.image_width;
    const scaleY = h / currentFrame.image_height;

    frameDetections.forEach((d) => {
      const [bx, by, bw, bh] = d.properties.bbox;
      const dmg = d.properties.damage_level;
      const color = dmg === "destroyed" || dmg === "major" ? "#ef4444" : dmg === "minor" ? "#f59e0b" : "#22c55e";
      ctx.strokeStyle = color;
      ctx.lineWidth = 2;
      ctx.strokeRect(bx * scaleX, by * scaleY, bw * scaleX, bh * scaleY);
      ctx.fillStyle = color;
      ctx.font = "12px sans-serif";
      ctx.fillText(`${d.properties.object_class} (${dmg})`, bx * scaleX, Math.max(14, by * scaleY - 4));
    });
  }, [currentFrame, frameDetections]);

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
          <span>
            Frame {index + 1} / {frames.length}: <strong>{currentFrame.frame_id}</strong> ({currentFrame.timestamp})
          </span>
        </div>
        <canvas
          ref={canvasRef}
          width={960}
          height={540}
          className="uav-canvas"
          aria-label={`Annotated UAV frame ${currentFrame.frame_id}`}
        />
      </div>

      <div className="card">
        <h3>Detections in {currentFrame.frame_id} (Table Alternative)</h3>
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
                  {d.geometry.coordinates[1].toFixed(5)}, {d.geometry.coordinates[0].toFixed(5)}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
