import React, { useEffect, useState } from "react";
import { fetchJson } from "../api";

export default function CoveragePage() {
  const [rows, setRows] = useState([]);

  useEffect(() => {
    fetchJson("/api/coverage").then(setRows).catch(() => {});
  }, []);

  return (
    <section aria-labelledby="coverage-heading">
      <h2 id="coverage-heading">Requirements Coverage</h2>
      <div className="card">
        <table>
          <thead>
            <tr>
              <th>ID</th>
              <th>Requirement</th>
              <th>Implementation</th>
              <th>Screen</th>
              <th>Source</th>
              <th>Tests</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.id}>
                <td><strong>{r.id}</strong></td>
                <td>{r.requirement}</td>
                <td>{r.implementation}</td>
                <td>{r.screen}</td>
                <td><code>{r.source}</code></td>
                <td><code>{r.tests}</code></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
