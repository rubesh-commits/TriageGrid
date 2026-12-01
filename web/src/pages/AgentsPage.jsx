import React from "react";

export default function AgentsPage({ analysis }) {
  const trace = analysis?.trace || [];
  return (
    <section aria-labelledby="agents-heading">
      <div className="page-header">
        <h2 id="agents-heading">Agents Execution Trace</h2>
        <p>
          Deterministic 5-agent pipeline. Building/road damage grades are{" "}
          <span className="mono">precomputed_fixture</span>;{" "}
          <span className="mono">person</span>, <span className="mono">vehicle</span>, and{" "}
          <span className="mono">flooded_area</span> are live observations.
        </p>
      </div>

      <div className="timeline">
        {trace.map((step, idx) => (
          <article key={step.agent} className="timeline-step">
            <div className="timeline-head">
              <h3 style={{ margin: 0 }}>
                {idx + 1}. {step.agent}
              </h3>
              <div className="controls-row" style={{ marginBottom: 0 }}>
                <span className="badge badge-ok">Completed</span>
                <span className="badge badge-neutral mono">{step.duration_ms} ms</span>
                <span className="badge badge-water mono">
                  {step.evidence_ids.length} evidence
                </span>
              </div>
            </div>

            <p style={{ margin: "0.3rem 0" }}>
              <strong>Inputs:</strong> {step.inputs_summary}
            </p>
            <p style={{ margin: "0.3rem 0 0.5rem" }}>
              <strong>Rationale:</strong> {step.rationale}
            </p>

            <details>
              <summary style={{ cursor: "pointer", fontSize: "0.82rem", fontWeight: 600 }}>
                Technical detail
              </summary>
              <pre className="json-block">{JSON.stringify(step.outputs, null, 2)}</pre>
            </details>
          </article>
        ))}
      </div>
    </section>
  );
}
