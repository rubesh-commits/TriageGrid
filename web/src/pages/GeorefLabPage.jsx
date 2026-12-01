import React, { useEffect, useState } from "react";
import { fetchJson } from "../api";

export default function GeorefLabPage() {
  const [form, setForm] = useState({
    lat: 12.98,
    lon: 80.22,
    height_m: 80,
    heading_deg: 0,
    pitch_deg: 90,
    u: 960,
    v: 400,
  });
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [evaluation, setEvaluation] = useState(null);

  useEffect(() => {
    fetchJson("/api/georeference/evaluation").then(setEvaluation).catch(() => {});
  }, []);

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");
    try {
      const data = await fetchJson("/api/georeference", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          uav: {
            lat: Number(form.lat),
            lon: Number(form.lon),
            height_m: Number(form.height_m),
            heading_deg: Number(form.heading_deg),
            pitch_deg: Number(form.pitch_deg),
          },
          camera: { fx: 1400, fy: 1400, cx: 960, cy: 540 },
          pixel: { u: Number(form.u), v: Number(form.v) },
        }),
      });
      setResult(data);
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <section aria-labelledby="georef-heading">
      <h2 id="georef-heading">Georeferencing Lab</h2>
      <div className="card">
        <h3>Pixel to Ground Calculator</h3>
        <form onSubmit={handleSubmit}>
          <div className="form-grid">
            {Object.entries(form).map(([key, val]) => (
              <label key={key}>
                {key}
                <input
                  type="number"
                  step="any"
                  value={val}
                  onChange={(e) => setForm((f) => ({ ...f, [key]: e.target.value }))}
                />
              </label>
            ))}
          </div>
          <button type="submit" className="btn-primary">Compute Ground Coordinates</button>
        </form>
        {error && <p role="alert" className="badge badge-danger">{error}</p>}
        {result && (
          <div aria-live="polite" style={{ marginTop: "0.75rem" }}>
            <p>
              <strong>Result:</strong> lat={result.lat}, lon={result.lon}
            </p>
            <p>
              <strong>Steps:</strong> a={result.steps.a}, b={result.steps.b}, ray_ned=[{result.steps.ray_ned.join(", ")}], t={result.steps.scale_t} m, dN={result.steps.delta_north_m} m, dE={result.steps.delta_east_m} m
            </p>
          </div>
        )}
      </div>

      {evaluation && (
        <div className="card">
          <h3>Accuracy Evaluation vs 10 m Target</h3>
          <p>
            Mean error: <strong>{evaluation.mean_error_m} m</strong> | Median: {evaluation.median_error_m} m | RMSE: {evaluation.rmse_m} m | P90: {evaluation.p90_error_m} m | Max: {evaluation.max_error_m} m | Under 10 m: {evaluation.pct_under_10m}% |{" "}
            <span className={`badge ${evaluation.meets_target ? "badge-ok" : "badge-danger"}`}>
              {evaluation.meets_target ? "MEETS 10 m TARGET" : "ABOVE TARGET"}
            </span>
          </p>
          <table>
            <thead>
              <tr>
                <th>Point ID</th>
                <th>True (lat, lon)</th>
                <th>Estimated (lat, lon)</th>
                <th>Error (m)</th>
              </tr>
            </thead>
            <tbody>
              {evaluation.points.slice(0, 15).map((pt) => (
                <tr key={pt.id}>
                  <td>{pt.id}</td>
                  <td>{pt.true_lat}, {pt.true_lon}</td>
                  <td>{pt.est_lat}, {pt.est_lon}</td>
                  <td>{pt.error_m}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
