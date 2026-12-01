import React from "react";

const REAL_VS_SIMULATED = [
  ["Georeferencing math, road routing, priority scoring, resource allocation, export, accuracy stats", "Real: computed live in app/core/"],
  ["Agent orchestration, traces, explanations", "Real: deterministic agents run on every analysis request"],
  ["Detections (class, bounding box, damage grade)", "Precomputed fixtures (seeded)"],
  ["UAV frames and GNSS/camera metadata", "Simulated synthetic aerial frames and flight metadata"],
  ["Satellite before/after tiles", "Simulated for this scenario"],
  ["Road network, facilities, population", "Illustrative scenario data (OSM-compatible)"],
  ["Georeferencing ground truth", "Synthetic truth with seeded sensor noise"],
];

export default function AboutPage() {
  return (
    <section aria-labelledby="about-heading">
      <h2 id="about-heading">About &amp; Limitations</h2>
      <div className="card">
        <h3>What is Real vs. Simulated</h3>
        <table>
          <thead>
            <tr>
              <th>Item</th>
              <th>Status</th>
            </tr>
          </thead>
          <tbody>
            {REAL_VS_SIMULATED.map(([item, status]) => (
              <tr key={item}>
                <td>{item}</td>
                <td>{status}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
