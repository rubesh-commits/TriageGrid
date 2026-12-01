import React, { useEffect, useState } from "react";
import { fetchJson } from "./api";
import OverviewPage from "./pages/OverviewPage";
import UavViewerPage from "./pages/UavViewerPage";
import SatellitePage from "./pages/SatellitePage";
import GeorefLabPage from "./pages/GeorefLabPage";
import AgentsPage from "./pages/AgentsPage";
import ResponsePlanPage from "./pages/ResponsePlanPage";
import DataExportsPage from "./pages/DataExportsPage";

const PAGES = [
  { id: "overview", label: "Overview" },
  { id: "uav", label: "UAV Viewer" },
  { id: "satellite", label: "Satellite Change" },
  { id: "georef", label: "Georeferencing Lab" },
  { id: "agents", label: "Agents" },
  { id: "plan", label: "Response Plan" },
  { id: "data", label: "Data & Exports" },
];

export default function App() {
  const [page, setPage] = useState("overview");
  const [scenarioData, setScenarioData] = useState(null);
  const [roads, setRoads] = useState(null);
  const [facilities, setFacilities] = useState([]);
  const [resources, setResources] = useState([]);
  const [analysis, setAnalysis] = useState(null);
  const [statusMsg, setStatusMsg] = useState("Loading scenario...");

  useEffect(() => {
    Promise.all([
      fetchJson("/api/scenario"),
      fetchJson("/api/roads"),
      fetchJson("/api/facilities"),
      fetchJson("/api/resources"),
      fetchJson("/api/analysis/run", { method: "POST" }),
    ])
      .then(([sc, rd, fac, res, an]) => {
        setScenarioData(sc);
        setRoads(rd);
        setFacilities(fac);
        setResources(res);
        setAnalysis(an);
        setStatusMsg("Scenario loaded and five-agent analysis ready.");
      })
      .catch((err) => setStatusMsg(`Error loading data: ${err.message}`));
  }, []);

  const zoneCount = scenarioData?.scenario?.zones?.length ?? 0;
  const baseCount = resources?.length ?? 0;
  const isReady = Boolean(analysis && scenarioData);

  return (
    <div className="app-shell">
      <a href="#main-content" className="skip-link">
        Skip to main content
      </a>

      <aside className="sidebar" aria-label="Application navigation">
        <div className="brand-lockup">
          <svg
            className="brand-mark"
            viewBox="0 0 32 32"
            fill="none"
            aria-hidden="true"
          >
            <rect width="32" height="32" rx="4" fill="#0f4c5c" />
            <path
              d="M7 16h18M16 7v18"
              stroke="#e6f0f2"
              strokeWidth="2"
              strokeLinecap="round"
            />
            <rect
              x="6"
              y="6"
              width="20"
              height="20"
              rx="2"
              stroke="#7dd3c8"
              strokeWidth="1.5"
            />
            <circle cx="16" cy="16" r="2.5" fill="#7dd3c8" />
          </svg>
          <div>
            <h1 className="brand-title">TriageGrid</h1>
            <p className="brand-sub">Flood operations console</p>
          </div>
        </div>

        <nav className="nav-list" aria-label="Primary navigation">
          {PAGES.map((p) => (
            <button
              key={p.id}
              type="button"
              className="nav-btn"
              aria-current={page === p.id ? "page" : undefined}
              onClick={() => setPage(p.id)}
            >
              {p.label}
            </button>
          ))}
        </nav>

        <div className="sidebar-foot">
          Deterministic 5-agent pipeline · Offline-first
        </div>
      </aside>

      <div className="workspace">
        <header className="status-strip" aria-label="Operations status">
          <div className="status-strip-group">
            <span className="status-kv">
              Scenario:{" "}
              <strong>{scenarioData?.scenario?.name || "Loading..."}</strong>
            </span>
            <span className="status-kv">
              Zones: <strong className="num">{zoneCount}</strong>
            </span>
            <span className="status-kv">
              Bases: <strong className="num">{baseCount}</strong>
            </span>
          </div>
          <div className="status-strip-group">
            <span className={`badge ${isReady ? "badge-ok" : "badge-warn"}`}>
              {isReady ? "Analysis ready" : "Loading"}
            </span>
          </div>
        </header>

        <main id="main-content">
          <div className="sr-only" aria-live="polite">
            {statusMsg}
          </div>
          {page === "overview" && (
            <OverviewPage
              scenarioData={scenarioData}
              roads={roads}
              facilities={facilities}
              analysis={analysis}
            />
          )}
          {page === "uav" && <UavViewerPage scenarioData={scenarioData} />}
          {page === "satellite" && <SatellitePage />}
          {page === "georef" && <GeorefLabPage />}
          {page === "agents" && <AgentsPage analysis={analysis} />}
          {page === "plan" && <ResponsePlanPage analysis={analysis} />}
          {page === "data" && <DataExportsPage scenarioData={scenarioData} />}
        </main>

        <footer>
          TriageGrid — Flood Assessment &amp; Response Planning · Synthetic urban
          flood scenario · MIT Licence · Map data &copy; OpenStreetMap
          contributors
        </footer>
      </div>
    </div>
  );
}
