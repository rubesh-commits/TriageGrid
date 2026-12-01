import React, { useEffect, useState } from "react";
import { fetchJson } from "../api";

export default function SatellitePage() {
  const [data, setData] = useState(null);
  const [splitPct, setSplitPct] = useState(50);
  const [showOverlay, setShowOverlay] = useState(true);
  const [imgError, setImgError] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    fetchJson("/api/satellite")
      .then(setData)
      .catch((err) => setError(err.message));
  }, []);

  if (error) {
    return (
      <section aria-labelledby="sat-heading">
        <h2 id="sat-heading">Satellite Change</h2>
        <p className="badge badge-danger">{error}</p>
      </section>
    );
  }

  const stats = data?.stats;
  const zones = data?.zones || [];
  const afterClip = `inset(0 0 0 ${splitPct}%)`;

  return (
    <section aria-labelledby="sat-heading">
      <div className="page-header">
        <h2 id="sat-heading">Satellite Before / After Change Detection</h2>
        <p>
          Illustrative, simulated satellite tiles — not real satellite imagery. Change detection is
          computed live from the two tiles.
        </p>
      </div>

      {stats && (
        <div className="kpi-grid">
          <div className="kpi-card">
            <div className="kpi-label">Before water</div>
            <p className="kpi-value">{stats.before_water_km2} km²</p>
          </div>
          <div className="kpi-card">
            <div className="kpi-label">After water</div>
            <p className="kpi-value">{stats.after_water_km2} km²</p>
          </div>
          <div className="kpi-card">
            <div className="kpi-label">New floodwater</div>
            <p className="kpi-value">{stats.new_water_km2} km²</p>
          </div>
          <div className="kpi-card">
            <div className="kpi-label">Scenario area</div>
            <p className="kpi-value">{stats.scenario_area_km2} km²</p>
          </div>
        </div>
      )}

      <div className="split-2">
        <div className="card">
          <h3>Before / After Comparison</h3>
          <div className="controls-row">
            <label className="field" style={{ flex: 1, minWidth: "180px" }}>
              Before / After split ({splitPct}% before · {100 - splitPct}% after)
              <input
                type="range"
                min={0}
                max={100}
                value={splitPct}
                onChange={(e) => setSplitPct(Number(e.target.value))}
              />
            </label>
            <label className="check-label">
              <input
                type="checkbox"
                checked={showOverlay}
                onChange={(e) => setShowOverlay(e.target.checked)}
              />
              Show change overlay
            </label>
            <a className="btn-secondary" href="/api/satellite/change.geojson" download>
              Download Change GeoJSON
            </a>
          </div>

          <div className="legend-row">
            <span className="legend-item">
              <span className="swatch" style={{ background: "#2563eb" }} />
              Blue: existing water
            </span>
            <span className="legend-item">
              <span className="swatch" style={{ background: "#ec4899" }} />
              Pink/red: new water / flood change
            </span>
            <span className="legend-item">
              <span className="swatch" style={{ background: "#f59e0b" }} />
              Amber: other land change
            </span>
          </div>

          {imgError && <p className="badge badge-danger">{imgError}</p>}

          <div className="satellite-split">
            <img
              src="/api/satellite/before"
              alt="Simulated pre-event satellite tile with the existing river"
              style={{ zIndex: 1 }}
              onError={() => setImgError("Failed to load pre-event satellite tile.")}
            />
            <img
              src="/api/satellite/after"
              alt="Simulated post-event satellite tile showing expanded floodwater"
              style={{ zIndex: 2, clipPath: afterClip }}
              onError={() => setImgError("Failed to load post-event satellite tile.")}
            />
            {showOverlay && (
              <img
                src="/api/satellite/change.png"
                alt="Change overlay: pink/red new water, amber changed land, blue existing water"
                style={{ zIndex: 3, clipPath: afterClip }}
                onError={() => setImgError("Failed to load satellite change overlay.")}
              />
            )}
            {splitPct > 8 && <span className="sat-label sat-label-left">BEFORE</span>}
            {splitPct < 92 && <span className="sat-label sat-label-right">AFTER</span>}
          </div>
        </div>

        <div className="card">
          <h3>Per-Zone Flood Change</h3>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Zone</th>
                  <th className="num">Before</th>
                  <th className="num">After</th>
                  <th className="num">New Water</th>
                </tr>
              </thead>
              <tbody>
                {zones.map((z) => (
                  <tr key={z.zone_id}>
                    <td>{z.zone_name}</td>
                    <td className="num mono">{Math.round(z.before_water_share * 100)}%</td>
                    <td className="num mono">{Math.round(z.after_water_share * 100)}%</td>
                    <td className="num mono">{Math.round(z.new_water_share * 100)}%</td>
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
