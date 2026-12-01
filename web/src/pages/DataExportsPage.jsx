import React from "react";

export default function DataExportsPage({ scenarioData }) {
  const sources = scenarioData?.scenario?.data_sources || [];
  return (
    <section aria-labelledby="data-heading">
      <h2 id="data-heading">Data &amp; Exports</h2>
      <div className="card">
        <h3>Download Georeferenced Detections</h3>
        <div className="controls-row">
          <a className="btn-primary" href="/api/export/detections.geojson" download>
            Download GeoJSON
          </a>
          <a className="btn-secondary" href="/api/export/detections.csv" download>
            Download CSV
          </a>
        </div>
      </div>

      <div className="card">
        <h3>Data Sources</h3>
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
                <td>{s.id}</td>
                <td>{s.name}</td>
                <td>{s.source_type}</td>
                <td>{s.timestamp}</td>
                <td>{s.status}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
