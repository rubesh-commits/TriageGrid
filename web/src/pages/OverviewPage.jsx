import React, { useEffect, useRef, useState } from "react";
import L from "leaflet";

export default function OverviewPage({ scenarioData, roads, facilities, analysis }) {
  const mapRef = useRef(null);
  const mapInstance = useRef(null);
  const [showDetections, setShowDetections] = useState(true);
  const [showRoads, setShowRoads] = useState(true);
  const [showZones, setShowZones] = useState(true);

  const detections = scenarioData?.detections?.features || [];
  const zones = scenarioData?.scenario?.zones || [];
  const ranked = analysis?.ranked_zones || [];
  const topZone = ranked[0] || null;
  const exposedPop = zones.reduce(
    (acc, z) => acc + Math.round(z.population * z.flooded_share),
    0
  );
  const blockedRoads = (roads?.features || []).filter(
    (r) => r.properties.status !== "open"
  ).length;

  useEffect(() => {
    if (!mapRef.current) return undefined;
    if (mapInstance.current) {
      mapInstance.current.remove();
    }
    const map = L.map(mapRef.current).setView([12.985, 80.22], 14);
    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      attribution: "&copy; OpenStreetMap contributors",
    }).addTo(map);

    if (showZones) {
      ranked.forEach((rz) => {
        const z = zones.find((item) => item.id === rz.zone_id);
        if (!z) return;
        const [minLon, minLat, maxLon, maxLat] = z.bbox;
        const color = rz.rank <= 2 ? "#a61b1b" : rz.rank <= 4 ? "#9a5b00" : "#1b5e36";
        L.rectangle(
          [
            [minLat, minLon],
            [maxLat, maxLon],
          ],
          { color, weight: 2, fillOpacity: 0.14 }
        )
          .bindPopup(`<strong>#${rz.rank} ${z.name}</strong><br/>Score: ${rz.priority_score}`)
          .addTo(map);
      });
    }

    if (showRoads && roads?.features) {
      roads.features.forEach((feat) => {
        const coords = feat.geometry.coordinates.map(([lon, lat]) => [lat, lon]);
        const st = feat.properties.status;
        const color = st === "open" ? "#1b5e36" : st === "flooded" ? "#1d5fa7" : "#a61b1b";
        const dashArray = st === "open" ? undefined : st === "flooded" ? "8 6" : "2 5";
        L.polyline(coords, { color, weight: st === "open" ? 2 : 4, dashArray })
          .bindPopup(`Road ${feat.properties.id}: ${st}`)
          .addTo(map);
      });
    }

    if (showDetections) {
      detections.forEach((d) => {
        const [lon, lat] = d.geometry.coordinates;
        L.circleMarker([lat, lon], { radius: 4, color: "#0f4c5c", fillOpacity: 0.8 })
          .bindPopup(
            `${d.properties.id}: ${d.properties.object_class} (${d.properties.damage_level})`
          )
          .addTo(map);
      });
    }

    (facilities || []).forEach((f) => {
      L.circleMarker([f.lat, f.lon], { radius: 6, color: "#9a5b00", fillOpacity: 0.9 })
        .bindPopup(`${f.name} (${f.facility_type})`)
        .addTo(map);
    });

    mapInstance.current = map;
    return () => {
      map.remove();
      mapInstance.current = null;
    };
  }, [detections, zones, ranked, roads, facilities, showDetections, showRoads, showZones]);

  return (
    <section aria-labelledby="overview-heading">
      <div className="page-header">
        <h2 id="overview-heading">Operations Overview</h2>
        <p>Live situational brief across zones, road passability, and critical facilities</p>
      </div>

      {topZone && (
        <div className="callout-priority" role="region" aria-label="Current priority">
          <div>
            <span className="section-label">Current priority</span>
            <div>
              <strong>
                #{topZone.rank} {topZone.zone_name}
              </strong>{" "}
              — Priority score <span className="mono">{topZone.priority_score}</span> ({topZone.why})
            </div>
          </div>
          <span className="badge badge-danger">Immediate dispatch</span>
        </div>
      )}

      <div className="kpi-grid">
        <div className="kpi-card">
          <div className="kpi-label">Zones</div>
          <p className="kpi-value">{zones.length}</p>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">Exposed population</div>
          <p className="kpi-value">{exposedPop.toLocaleString()}</p>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">Critical facilities</div>
          <p className="kpi-value">{facilities.length}</p>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">Blocked / flooded roads</div>
          <p className="kpi-value">{blockedRoads}</p>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">Top priority zone</div>
          <p className="kpi-value" style={{ fontSize: "1.05rem" }}>
            {topZone ? topZone.zone_name : "—"}
          </p>
        </div>
      </div>

      <div className="split-2">
        <div className="card">
          <h3>Operational Map</h3>
          <div className="controls-row" role="group" aria-label="Map layer toggles">
            <label className="check-label">
              <input
                type="checkbox"
                checked={showZones}
                onChange={(e) => setShowZones(e.target.checked)}
              />
              Priority zones
            </label>
            <label className="check-label">
              <input
                type="checkbox"
                checked={showRoads}
                onChange={(e) => setShowRoads(e.target.checked)}
              />
              Road network
            </label>
            <label className="check-label">
              <input
                type="checkbox"
                checked={showDetections}
                onChange={(e) => setShowDetections(e.target.checked)}
              />
              Detections ({detections.length})
            </label>
          </div>
          <div className="legend-row" aria-label="Map legend">
            <span className="legend-item">
              <span className="swatch" style={{ background: "#a61b1b" }} />
              Priority zones #1–2: red / highest
            </span>
            <span className="legend-item">
              <span className="swatch" style={{ background: "#9a5b00" }} />
              Priority zones #3–4: amber / medium
            </span>
            <span className="legend-item">
              <span className="swatch" style={{ background: "#1b5e36" }} />
              Priority zones #5–6: green / lower
            </span>
            <span className="legend-item">
              <span className="swatch" style={{ background: "#1b5e36" }} />
              Roads: open — solid green line
            </span>
            <span className="legend-item">
              <span className="swatch" style={{ background: "#1d5fa7" }} />
              Roads: flooded — blue dashed line
            </span>
            <span className="legend-item">
              <span className="swatch" style={{ background: "#a61b1b" }} />
              Roads: blocked/damaged — red dotted line
            </span>
            <span className="legend-item">
              <span className="swatch" style={{ background: "#9a5b00", borderRadius: "50%" }} />
              Facilities — orange marker
            </span>
            <span className="legend-item">
              <span className="swatch" style={{ background: "#0f4c5c", borderRadius: "50%" }} />
              Precomputed detections — teal marker
            </span>
          </div>
          <div ref={mapRef} className="map-box" aria-label="Disaster assessment map" />
        </div>

        <div className="card">
          <h3>Ranked Zones</h3>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Rank</th>
                  <th>Zone</th>
                  <th className="num">Score</th>
                  <th className="num">Pop.</th>
                  <th className="num">Flood</th>
                </tr>
              </thead>
              <tbody>
                {ranked.map((rz) => {
                  const z = zones.find((item) => item.id === rz.zone_id);
                  return (
                    <tr key={rz.zone_id}>
                      <td className="mono">#{rz.rank}</td>
                      <td>{rz.zone_name}</td>
                      <td className="num mono">{rz.priority_score}</td>
                      <td className="num">{z?.population?.toLocaleString() ?? "—"}</td>
                      <td className="num">
                        {z ? `${Math.round(z.flooded_share * 100)}%` : "—"}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </section>
  );
}
