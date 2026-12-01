import React from "react";

export default function AgentsPage({ analysis }) {
  const trace = analysis?.trace || [];
  return (
    <section aria-labelledby="agents-heading">
      <h2 id="agents-heading">Agents Trace</h2>
      {trace.map((step, idx) => (
        <article key={step.agent} className="card">
          <h3>{idx + 1}. {step.agent}</h3>
          <p><strong>Inputs:</strong> {step.inputs_summary}</p>
          <p><strong>Rationale:</strong> {step.rationale}</p>
          <p><strong>Duration:</strong> {step.duration_ms} ms | <strong>Evidence IDs:</strong> {step.evidence_ids.length}</p>
        </article>
      ))}
    </section>
  );
}
