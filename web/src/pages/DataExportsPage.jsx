import React from "react";

const EXPORT_GROUPS = [
  {
    category: "Analysis Outputs",
    items: [
      {
        title: "Georeferenced Detections (GeoJSON)",
        format: "GeoJSON",
        description: "Point features with class, damage grade, confidence, bbox, and zone.",
        href: "/api/export/detections.geojson",
      },
      {
        title: "Georeferenced Detections (CSV)",
        format: "CSV",
        description: "Tabular export of all detection records with lat/lon coordinates.",
        href: "/api/export/detections.csv",
      },
    ],
  },
  {
    category: "Satellite Change",
    items: [
      {
        title: "Flood Change Polygons",
        format: "GeoJSON",
        description: "Per-zone flood expansion derived from before/after raster differencing.",
        href: "/api/satellite/change.geojson",
      },
    ],
  },
  {
    category: "Imagery & Video",
    items: [
      {
        title: "Annotated UAV Video",
        format: "MP4",
        description: "Rendered UAV sequence with bounding boxes and damage overlays.",
        href: "/api/media/annotated_video",
      },
    ],
  },
  {
    category: "Raw Data",
    items: [
      {
        title: "Road Network",
        format: "GeoJSON",
        description: "Road segments with length, speed, and open/flooded/blocked status.",
        href: "/api/roads",
      },
      {
        title: "Scenario Metadata",
        format: "JSON",
        description: "Scenario bounding box, zones, population, and flight metadata.",
        href: "/api/scenario",
      },
    ],
  },
];

export default function DataExportsPage({ scenarioData }) {
  const sources = scenarioData?.scenario?.data_sources || [];
  return (
    <section aria-labelledby="data-heading">
      <div className="page-header">
        <h2 id="data-heading">Data &amp; Exports</h2>
        <p>Download georeferenced records, road networks, satellite change, and media</p>
      </div>

      {EXPORT_GROUPS.map((group) => (
        <div key={group.category} style={{ marginBottom: "1rem" }}>
          <h3 className="section-label">{group.category}</h3>
          <div className="export-grid">
            {group.items.map((item) => (
              <div key={item.title} className="export-card">
                <div>
                  <div className="controls-row" style={{ justifyContent: "space-between", marginBottom: "0.35rem" }}>
                    <strong>{item.title}</strong>
                    <span className="badge badge-neutral mono">{item.format}</span>
                  </div>
                  <p style={{ margin: 0, fontSize: "0.82rem", color: "var(--muted)" }}>
                    {item.description}
                  </p>
                </div>
                <a className="btn-secondary" href={item.href} download>
                  Download {item.format}
                </a>
              </div>
            ))}
          </div>
        </div>
      ))}

      <div className="card">
        <h3>Data Sources</h3>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>ID</th>
                <th>Name</th>
                <th>Type</th>
                <th>Timestamp</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {sources.map((s) => (
                <tr key={s.id}>
                  <td className="mono">{s.id}</td>
                  <td>{s.name}</td>
                  <td className="mono">{s.source_type}</td>
                  <td className="mono">{s.timestamp}</td>
                  <td>
                    <span className="badge badge-neutral">{s.status}</span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </section>
  );
}
