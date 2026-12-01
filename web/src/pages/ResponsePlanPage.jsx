import React from "react";

export default function ResponsePlanPage({ analysis }) {
  const ranked = analysis?.ranked_zones || [];
  const plan = analysis?.deployment_plan || { assignments: [], unmet_needs: [] };

  return (
    <section aria-labelledby="plan-heading">
      <h2 id="plan-heading">Response Plan</h2>
      <div className="card">
        <h3>Ranked Priority Zones</h3>
        <table>
          <thead>
            <tr>
              <th>Rank</th>
              <th>Zone</th>
              <th>Score</th>
              <th>Why (Factors)</th>
            </tr>
          </thead>
          <tbody>
            {ranked.map((z) => (
              <tr key={z.zone_id}>
                <td>#{z.rank}</td>
                <td>{z.zone_name}</td>
                <td>{z.priority_score}</td>
                <td>{z.why}</td>
              </tr>
            ))}
          </tbody>
        </table>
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
