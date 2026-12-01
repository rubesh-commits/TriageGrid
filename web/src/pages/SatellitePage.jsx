import React, { useEffect, useRef, useState } from "react";
import L from "leaflet";
import { fetchJson } from "../api";

function Stat({ label, value, hint }) {
  return (
    <div className="card">
      <div>{label}</div>
      <p className="kpi-value">{value}</p>
      {hint && <p className="muted">{hint}</p>}
    </div>
  );
}

export default function SatellitePage() {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [split, setSplit] = useState(50);
  const [showChange, setShowChange] = useState(true);
  const mapRef = useRef(null);
  const mapInstance = useRef(null);
  const changeLayerRef = useRef(null);

  useEffect(() => {
    fetchJson("/api/satellite")
      .then(setData)
      .catch((err) => setError(err.message));
  }, []);

  useEffect(() => {
    if (!data || !mapRef.current) return undefined;
    if (mapInstance.current) mapInstance.current.remove();

    const [minLon, minLat, maxLon, maxLat] = data.bbox;
    const bounds = [
      [minLat, minLon],
      [maxLat, maxLon],
    ];
    const map = L.map(mapRef.current);
    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      attribution: "&copy; OpenStreetMap contributors",
    }).addTo(map);

    L.imageOverlay("/api/satellite/after", bounds, { opacity: 0.9 })
      .bindPopup("Post-event satellite tile (synthetic)")
      .addTo(map);
    changeLayerRef.current = L.imageOverlay("/api/satellite/change.png", bounds, {
      opacity: 0.9,
      interactive: false,
    }).addTo(map);

    map.fitBounds(bounds, { padding: [10, 10] });
    mapInstance.current = map;
    return () => {
      map.remove();
      mapInstance.current = null;
      changeLayerRef.current = null;
    };
  }, [data]);

  useEffect(() => {
    changeLayerRef.current?.setOpacity(showChange ? 0.9 : 0);
  }, [showChange]);

  if (error) {
    return (
      <section aria-labelledby="satellite-heading">
        <h2 id="satellite-heading">Satellite Change</h2>
        <p role="alert" className="badge badge-danger">{error}</p>
      </section>
    );
  }

  if (!data) {
    return (
      <section aria-labelledby="satellite-heading">
        <h2 id="satellite-heading">Satellite Change</h2>
        <p>Loading satellite analysis…</p>
      </section>
    );
  }

  const clip = `inset(0 0 0 ${split}%)`;

  return (
    <section aria-labelledby="satellite-heading">
      <h2 id="satellite-heading">Satellite Change</h2>
      <p className="muted">
        Pre-event <strong>{data.before_timestamp}</strong> vs post-event{" "}
        <strong>{data.after_timestamp}</strong>. {data.detection_method}.
      </p>

      <div className="kpi-grid">
        <Stat
          label="New water"
          value={`${data.new_water_km2.toFixed(2)} km²`}
          hint={`${data.before_water_pct}% → ${data.after_water_pct}% of scene`}
        />
        <Stat
          label="Change area"
          value={`${data.changed_pct}%`}
          hint={`${data.change_features} change blocks in GeoJSON`}
        />
        <Stat
          label="Scene area"
          value={`${data.scenario_area_km2.toFixed(2)} km²`}
          hint={`${data.image_width}×${data.image_height} px`}
        />
        <Stat
          label="Changed land"
          value={`${data.changed_land_km2.toFixed(2)} km²`}
          hint="Non-water RGB change (debris / bare soil)"
        />
      </div>

      <div className="card">
        <h3>Before / After Comparison</h3>
        <p className="muted">
          Drag the slider to reveal the post-event tile. Red areas in the change
          overlay are newly flooded; amber areas are non-water change.
        </p>
        <div className="satellite-split">
          <img src="/api/satellite/before" alt="Pre-event satellite tile" />
          <img
            src="/api/satellite/after"
            alt="Post-event satellite tile"
            className="satellite-after"
            style={{ clipPath: clip }}
          />
          {showChange && (
            <img
              src="/api/satellite/change.png"
              alt="Satellite change overlay: new water in red, other change in amber"
              className="satellite-after"
              style={{ clipPath: clip, opacity: 0.9 }}
            />
          )}
        </div>
        <div className="controls-row">
          <label>
            Split
            <input
              type="range"
              min="0"
              max="100"
              value={split}
              onChange={(e) => setSplit(Number(e.target.value))}
            />
          </label>
          <label>
            <input
              type="checkbox"
              checked={showChange}
              onChange={(e) => setShowChange(e.target.checked)}
            />
            Change overlay
          </label>
          <a className="btn-secondary" href="/api/satellite/change.geojson" download>
            Download change GeoJSON
          </a>
        </div>
      </div>

      <div className="card">
        <h3>Map View (image overlays)</h3>
        <div ref={mapRef} className="map-box" aria-label="Satellite change map" />
      </div>

      <div className="card">
        <div className="controls-row">
          <h3 style={{ margin: 0 }}>Per-Zone Exposure</h3>
          <label>
            <input
              type="checkbox"
              checked={showChange}
              onChange={(e) => setShowChange(e.target.checked)}
            />
            Change overlay on map
          </label>
        </div>
        <table>
          <thead>
            <tr>
              <th>Zone</th>
              <th>Pre-event water</th>
              <th>Post-event water</th>
              <th>New water</th>
              <th>New water (km²)</th>
              <th>Reported flooded share</th>
            </tr>
          </thead>
          <tbody>
            {data.zones.map((z) => (
              <tr key={z.zone_id}>
                <td>{z.zone_name}</td>
                <td>{Math.round(z.before_water_share * 100)}%</td>
                <td>{Math.round(z.after_water_share * 100)}%</td>
                <td>{Math.round(z.new_water_share * 100)}%</td>
                <td>{z.new_water_km2.toFixed(3)}</td>
                <td>{Math.round((z.reported_flooded_share ?? 0) * 100)}%</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
