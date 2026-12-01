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
  const damagedBuildings = detections.filter(
    (d) => d.properties.object_class === "building" && ["major", "destroyed"].includes(d.properties.damage_level)
  ).length;
  const blockedRoads = (roads?.features || []).filter((r) => r.properties.status !== "open").length;
  const isolatedZones = Object.values(analysis?.zone_spatial || {}).filter((z) => z.accessibility < 0.5).length;

  useEffect(() => {
    if (!mapRef.current) return;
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
        const color = rz.rank <= 2 ? "#b91c1c" : rz.rank <= 4 ? "#b45309" : "#15803d";
        L.rectangle(
          [
            [minLat, minLon],
            [maxLat, maxLon],
          ],
          { color, weight: 2, fillOpacity: 0.15 }
        )
          .bindPopup(`<strong>#${rz.rank} ${z.name}</strong><br/>Score: ${rz.priority_score}`)
          .addTo(map);
      });
    }

    if (showRoads && roads?.features) {
      roads.features.forEach((feat) => {
        const coords = feat.geometry.coordinates.map(([lon, lat]) => [lat, lon]);
        const st = feat.properties.status;
        const color = st === "open" ? "#15803d" : st === "flooded" ? "#2563eb" : "#b91c1c";
        L.polyline(coords, { color, weight: st === "open" ? 2 : 4 })
          .bindPopup(`Road ${feat.properties.id}: ${st}`)
          .addTo(map);
      });
    }

    if (showDetections) {
      detections.forEach((d) => {
        const [lon, lat] = d.geometry.coordinates;
        L.circleMarker([lat, lon], { radius: 5, color: "#1e3a8a", fillOpacity: 0.8 })
          .bindPopup(
            `${d.properties.id}: ${d.properties.object_class} (${d.properties.damage_level})`
          )
          .addTo(map);
      });
    }

    (facilities || []).forEach((f) => {
      L.circleMarker([f.lat, f.lon], { radius: 7, color: "#7c3aed", fillOpacity: 0.9 })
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
      <h2 id="overview-heading">Overview</h2>
      <div className="kpi-grid">
        <div className="card">
          <div>Total detections</div>
          <p className="kpi-value">{detections.length}</p>
        </div>
        <div className="card">
          <div>Major / destroyed buildings</div>
          <p className="kpi-value">{damagedBuildings}</p>
        </div>
        <div className="card">
          <div>Flooded / blocked road segments</div>
          <p className="kpi-value">{blockedRoads}</p>
        </div>
        <div className="card">
          <div>Isolated zones (&lt;50% access)</div>
          <p className="kpi-value">{isolatedZones}</p>
        </div>
      </div>

      <div className="card">
        <div className="controls-row" role="group" aria-label="Map layer toggles">
          <label>
            <input type="checkbox" checked={showZones} onChange={(e) => setShowZones(e.target.checked)} />
            Priority zones
          </label>
          <label>
            <input type="checkbox" checked={showRoads} onChange={(e) => setShowRoads(e.target.checked)} />
            Road network
          </label>
          <label>
            <input type="checkbox" checked={showDetections} onChange={(e) => setShowDetections(e.target.checked)} />
            Detections
          </label>
        </div>
        <div ref={mapRef} className="map-box" aria-label="Disaster assessment map" />
      </div>

      <div className="card">
        <h3>Zone Summary (Table Alternative)</h3>
        <table>
          <thead>
            <tr>
              <th>Rank</th>
              <th>Zone</th>
              <th>Priority Score</th>
              <th>Population</th>
              <th>Flooded Share</th>
              <th>Why</th>
            </tr>
          </thead>
          <tbody>
            {ranked.map((rz) => {
              const z = zones.find((item) => item.id === rz.zone_id);
              return (
                <tr key={rz.zone_id}>
                  <td>#{rz.rank}</td>
                  <td>{rz.zone_name}</td>
                  <td>{rz.priority_score}</td>
                  <td>{z?.population ?? "-"}</td>
                  <td>{z ? `${Math.round(z.flooded_share * 100)}%` : "-"}</td>
                  <td>{rz.why}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </section>
  );
}
