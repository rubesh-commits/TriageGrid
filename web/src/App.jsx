import React, { useEffect, useState } from "react";
import { fetchJson } from "./api";
import OverviewPage from "./pages/OverviewPage";
import UavViewerPage from "./pages/UavViewerPage";
import SatellitePage from "./pages/SatellitePage";
import GeorefLabPage from "./pages/GeorefLabPage";
import AgentsPage from "./pages/AgentsPage";
import ResponsePlanPage from "./pages/ResponsePlanPage";
import DataExportsPage from "./pages/DataExportsPage";

function NavIcon({ id }) {
  const props = {
    className: "nav-icon",
    viewBox: "0 0 20 20",
    fill: "none",
    stroke: "currentColor",
    strokeWidth: "1.6",
    "aria-hidden": "true",
  };
  switch (id) {
    case "overview":
      return (
        <svg {...props}>
          <rect x="3" y="3" width="6" height="6" rx="1" />
          <rect x="11" y="3" width="6" height="6" rx="1" />
          <rect x="3" y="11" width="6" height="6" rx="1" />
          <rect x="11" y="11" width="6" height="6" rx="1" />
        </svg>
      );
    case "uav":
      return (
        <svg {...props}>
          <rect x="2.5" y="5" width="15" height="10.5" rx="1.5" />
          <circle cx="10" cy="10.25" r="2.8" />
        </svg>
      );
    case "satellite":
      return (
        <svg {...props}>
          <path d="M10 3l7 4-7 4-7-4 7-4z" />
          <path d="M3 11l7 4 7-4" />
          <path d="M3 14.5l7 4 7-4" />
        </svg>
      );
    case "georef":
      return (
        <svg {...props}>
          <circle cx="10" cy="10" r="6" />
          <path d="M10 2v3M10 15v3M2 10h3M15 10h3" />
        </svg>
      );
    case "agents":
      return (
        <svg {...props}>
          <circle cx="4.5" cy="10" r="2" />
          <circle cx="10" cy="4.5" r="2" />
          <circle cx="15.5" cy="10" r="2" />
          <circle cx="10" cy="15.5" r="2" />
          <path d="M6.2 8.7l2.5-2.5M11.3 6.2l2.5 2.5M13.8 11.3l-2.5 2.5M8.7 13.8l-2.5-2.5" />
        </svg>
      );
    case "plan":
      return (
        <svg {...props}>
          <path d="M4 16V4M4 4h9l-2 3 2 3H4" />
        </svg>
      );
    default:
      return (
        <svg {...props}>
          <path d="M10 3v9M6.5 9.5L10 13l3.5-3.5M3.5 15.5h13" />
        </svg>
      );
  }
}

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
    // Load scenario, GIS layers, and deterministic 5-agent analysis once on mount.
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
          <svg className="brand-mark" viewBox="0 0 32 32" fill="none" aria-hidden="true">
            <rect width="32" height="32" rx="4" fill="#0b6e75" />
            <path d="M7 16h18M16 7v18" stroke="#e6f2f3" strokeWidth="2" strokeLinecap="round" />
            <rect x="6" y="6" width="20" height="20" rx="2" stroke="#7dd3c8" strokeWidth="1.5" />
            <circle cx="16" cy="16" r="2.5" fill="#7dd3c8" />
          </svg>
          <div>
            <h1 className="brand-title">TriageGrid</h1>
            <p className="brand-sub">Flood operations console</p>
          </div>
        </div>

        <div className="nav-section-label">Operations</div>
        <nav className="nav-list" aria-label="Primary navigation">
          {PAGES.map((p) => {
            const active = page === p.id;
            return (
              <button
                key={p.id}
                type="button"
                className="nav-btn"
                aria-current={active ? "page" : undefined}
                onClick={() => setPage(p.id)}
              >
                <span className="nav-btn-left">
                  <NavIcon id={p.id} />
                  <span>{p.label}</span>
                </span>
                {active && (
                  <span aria-hidden="true" style={{ fontSize: "0.85rem", opacity: 0.9 }}>
                    &rsaquo;
                  </span>
                )}
              </button>
            );
          })}
        </nav>

        <div className="sidebar-foot">
          Deterministic 5-agent pipeline · Synthetic scenario
        </div>
      </aside>

      <div className="workspace">
        <header className="status-strip" aria-label="Operations status">
          <div className="status-strip-group">
            <span className="status-kv">
              Scenario: <strong>{scenarioData?.scenario?.name || "Loading..."}</strong>
            </span>
            <span className="status-sep" aria-hidden="true">|</span>
            <span className="status-kv">
              Zones: <strong className="num">{zoneCount}</strong>
            </span>
            <span className="status-sep" aria-hidden="true">|</span>
            <span className="status-kv">
              Bases: <strong className="num">{baseCount}</strong>
            </span>
          </div>
          <div className="status-strip-group">
            <span className={`badge ${isReady ? "badge-ok" : "badge-warn"}`}>
              <span className="status-dot" aria-hidden="true" />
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
          TriageGrid — Flood Assessment &amp; Response Planning · Synthetic urban flood scenario ·
          MIT Licence · Map data &copy; OpenStreetMap contributors
        </footer>
      </div>
    </div>
  );
}
