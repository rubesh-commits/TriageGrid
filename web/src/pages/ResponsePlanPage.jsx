import React, { useEffect, useRef } from "react";
import L from "leaflet";

const UNIT_COLORS = {
  rescue_boat: "#2563eb",
  sar_team: "#dc2626",
  ambulance: "#7c3aed",
  relief_truck: "#15803d",
  medical_team: "#db2777",
};

export default function ResponsePlanPage({ analysis }) {
  const ranked = analysis?.ranked_zones || [];
  const plan = analysis?.deployment_plan || { assignments: [], unmet_needs: [] };
  const mapRef = useRef(null);
  const mapInstance = useRef(null);

  useEffect(() => {
    if (!mapRef.current) return undefined;
    if (mapInstance.current) mapInstance.current.remove();

    const map = L.map(mapRef.current);
    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      attribution: "&copy; OpenStreetMap contributors",
    }).addTo(map);

    const latLngs = [];
    (plan.assignments || []).forEach((a) => {
      const coords = (a.route_coordinates || []).map(([lon, lat]) => [lat, lon]);
      if (coords.length === 0) return;
      latLngs.push(...coords);
      const color = UNIT_COLORS[a.unit_type] || "#334155";
      L.polyline(coords, { color, weight: 4, opacity: 0.85 })
        .bindPopup(
          `<strong>${a.unit_type}</strong><br/>${a.base_name} → ${a.zone_name}<br/>${a.vehicle_type}, ${a.travel_time_min} min, ${a.distance_m} m`
        )
        .addTo(map);
      L.circleMarker(coords[coords.length - 1], {
        radius: 6,
        color,
        fillOpacity: 1,
      })
        .bindPopup(`${a.zone_name} (#${a.priority_rank})`)
        .addTo(map);
    });

    if (latLngs.length > 0) {
      map.fitBounds(latLngs, { padding: [24, 24] });
    } else {
      map.setView([12.985, 80.22], 14);
    }

    mapInstance.current = map;
    return () => {
      map.remove();
      mapInstance.current = null;
    };
  }, [plan]);

  const assignments = plan.assignments || [];
  const unmet = plan.unmet_needs || [];
  const avgEta =
    assignments.length > 0
      ? (
          assignments.reduce((sum, a) => sum + (a.travel_time_min || 0), 0) /
          assignments.length
        ).toFixed(1)
      : "0.0";

  return (
    <section aria-labelledby="plan-heading">
      <div className="page-header">
        <h2 id="plan-heading">Response Plan</h2>
        <p>Priority ranking, shortest-time dispatch routes, and unmet resource needs</p>
      </div>

      <div className="kpi-grid">
        <div className="kpi-card">
          <div className="kpi-label">Assignments</div>
          <p className="kpi-value">{assignments.length}</p>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">Unmet needs</div>
          <p className="kpi-value">{unmet.length}</p>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">Average ETA</div>
          <p className="kpi-value">{avgEta} min</p>
        </div>
      </div>

      <div className="card">
        <h3>Ranked Priority Zones</h3>
        <p>
          <small>
            Damage grades: <code>precomputed_fixture</code>. Flood exposure: max of scenario
            baseline and live classical-CV flood coverage.
          </small>
        </p>
        <table>
          <thead>
            <tr>
              <th>Rank</th>
              <th>Zone</th>
              <th>Score</th>
              <th>Observed Flood</th>
              <th>Why (Factors)</th>
            </tr>
          </thead>
          <tbody>
            {ranked.map((z) => (
              <tr key={z.zone_id}>
                <td>#{z.rank}</td>
                <td>{z.zone_name}</td>
                <td>{z.priority_score}</td>
                <td>
                  {typeof z.observed_flood_share === "number"
                    ? `${Math.round(z.observed_flood_share * 100)}%`
                    : "—"}
                </td>
                <td>{z.why}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="card">
        <h3>Assigned Routes on Map</h3>
        <div ref={mapRef} className="map-box" aria-label="Assigned response routes map" />
      </div>

      <div className="card">
        <h3>Resource Assignments ({plan.assignments.length})</h3>
        <table>
          <thead>
            <tr>
              <th>Zone</th>
              <th>Unit</th>
              <th>Vehicle</th>
              <th>From Base</th>
              <th>ETA (min)</th>
              <th>Distance (m)</th>
              <th>Reason</th>
            </tr>
          </thead>
          <tbody>
            {plan.assignments.map((a, idx) => (
              <tr key={`${a.zone_id}-${a.unit_type}-${idx}`}>
                <td>#{a.priority_rank} {a.zone_name}</td>
                <td>{a.unit_type}</td>
                <td>{a.vehicle_type}</td>
                <td>{a.base_name}</td>
                <td>{a.travel_time_min}</td>
                <td>{a.distance_m}</td>
                <td>{a.reason}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {plan.unmet_needs.length > 0 && (
        <div className="card">
          <h3>Unmet Needs ({plan.unmet_needs.length})</h3>
          <ul>
            {plan.unmet_needs.map((u, idx) => (
              <li key={idx}>
                <strong>{u.zone_name}</strong> — {u.unit_type}: {u.reason}
              </li>
            ))}
          </ul>
        </div>
      )}
    </section>
  );
}
