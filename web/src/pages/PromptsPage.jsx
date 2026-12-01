import React, { useEffect, useState } from "react";
import { fetchJson } from "../api";

export default function PromptsPage() {
  const [prompts, setPrompts] = useState([]);

  useEffect(() => {
    fetchJson("/api/prompts").then(setPrompts).catch(() => {});
  }, []);

  return (
    <section aria-labelledby="prompts-heading">
      <h2 id="prompts-heading">Agent Prompts</h2>
      {prompts.map((p) => (
        <article key={p.agent} className="card">
          <h3>{p.agent} — {p.role}</h3>
          <p><strong>Goal:</strong> {p.goal}</p>
          <p><strong>Inputs:</strong> <code>{p.input_schema}</code></p>
          <p><strong>Outputs:</strong> <code>{p.output_schema}</code></p>
          <p><strong>Refusal rules:</strong> {p.refusal_rules}</p>
          <ul>
            {p.constraints.map((c, idx) => <li key={idx}>{c}</li>)}
          </ul>
        </article>
      ))}
    </section>
  );
}
