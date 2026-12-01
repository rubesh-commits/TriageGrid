import React, { useEffect, useState } from "react";
import { fetchJson } from "./api";
import OverviewPage from "./pages/OverviewPage";
import UavViewerPage from "./pages/UavViewerPage";
import GeorefLabPage from "./pages/GeorefLabPage";
import AgentsPage from "./pages/AgentsPage";
import ResponsePlanPage from "./pages/ResponsePlanPage";
import DataExportsPage from "./pages/DataExportsPage";
import CoveragePage from "./pages/CoveragePage";
import PromptsPage from "./pages/PromptsPage";
import AboutPage from "./pages/AboutPage";

const PAGES = [
  { id: "overview", label: "Overview" },
  { id: "uav", label: "UAV Viewer" },
  { id: "georef", label: "Georeferencing Lab" },
  { id: "agents", label: "Agents" },
  { id: "plan", label: "Response Plan" },
  { id: "data", label: "Data & Exports" },
  { id: "coverage", label: "Requirements Coverage" },
  { id: "prompts", label: "Prompts" },
  { id: "about", label: "About & Limitations" },
];

export default function App() {
  const [page, setPage] = useState("overview");
  const [scenarioData, setScenarioData] = useState(null);
  const [roads, setRoads] = useState(null);
  const [facilities, setFacilities] = useState([]);
  const [analysis, setAnalysis] = useState(null);
  const [statusMsg, setStatusMsg] = useState("Loading scenario...");

  useEffect(() => {
    Promise.all([
      fetchJson("/api/scenario"),
      fetchJson("/api/roads"),
      fetchJson("/api/facilities"),
      fetchJson("/api/analysis/run", { method: "POST" }),
    ])
      .then(([sc, rd, fac, an]) => {
        setScenarioData(sc);
        setRoads(rd);
        setFacilities(fac);
        setAnalysis(an);
        setStatusMsg("Scenario loaded and five-agent analysis ready.");
      })
      .catch((err) => setStatusMsg(`Error loading data: ${err.message}`));
  }, []);

  return (
    <>
      <a href="#main-content" className="skip-link">Skip to main content</a>
      <header>
        <h1>ResQNet — Agentic AI Disaster Assessment &amp; Emergency Response</h1>
        <p className="subtitle">
          {scenarioData?.scenario?.name || "Loading..."}
        </p>
      </header>
      <nav aria-label="Primary navigation">
        {PAGES.map((p) => (
          <button
            key={p.id}
            type="button"
            aria-current={page === p.id ? "page" : undefined}
            onClick={() => setPage(p.id)}
          >
            {p.label}
          </button>
        ))}
      </nav>
      <main id="main-content">
        <div className="sr-only" aria-live="polite">{statusMsg}</div>
        {page === "overview" && (
          <OverviewPage
            scenarioData={scenarioData}
            roads={roads}
            facilities={facilities}
            analysis={analysis}
          />
        )}
        {page === "uav" && <UavViewerPage scenarioData={scenarioData} />}
        {page === "georef" && <GeorefLabPage />}
        {page === "agents" && <AgentsPage analysis={analysis} />}
        {page === "plan" && <ResponsePlanPage analysis={analysis} />}
        {page === "data" && <DataExportsPage scenarioData={scenarioData} />}
        {page === "coverage" && <CoveragePage />}
        {page === "prompts" && <PromptsPage />}
        {page === "about" && <AboutPage />}
      </main>
      <footer>
        ResQNet · Synthetic urban flood scenario · MIT Licence · Map data &copy; OpenStreetMap contributors
      </footer>
    </>
  );
}
