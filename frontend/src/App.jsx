import React, { useCallback, useEffect, useState } from "react";
import {
  Activity,
  CloudSunRain,
  Database,
  Droplets,
  LayoutDashboard,
  Map as MapIcon,
  MapPin,
  Megaphone,
  Menu,
  Satellite,
  Scale,
  Search,
  ShieldCheck,
  X,
} from "lucide-react";
import { api, loadSavedUser } from "./services/api.js";
import DashboardPage from "./pages/DashboardPage.jsx";
import MapPage from "./pages/MapPage.jsx";
import MonitoringPage from "./pages/MonitoringPage.jsx";
import SatellitePage from "./pages/SatellitePage.jsx";
import ReportPage from "./pages/ReportPage.jsx";
import DroughtPage from "./pages/DroughtPage.jsx";
import AllocationPage from "./pages/AllocationPage.jsx";
import AdminPage from "./pages/AdminPage.jsx";
import SourcesPage from "./pages/SourcesPage.jsx";

const NAV_ITEMS = [
  { id: "dashboard", label: "Overview", icon: LayoutDashboard },
  { id: "map", label: "GIS Water Map", icon: MapIcon },
  { id: "monitoring", label: "Water Monitoring", icon: Activity },
  { id: "satellite", label: "Satellite Compare", icon: Satellite },
  { id: "drought", label: "Drought Indicators", icon: CloudSunRain },
  { id: "allocation", label: "Fair Distribution", icon: Scale },
  { id: "report", label: "Report Shortage", icon: Megaphone },
  { id: "track", label: "Track Report", icon: Search },
  { id: "sources", label: "Sources & About", icon: Database },
  { id: "admin", label: "Admin Console", icon: ShieldCheck },
];

const REGION_OPTIONS = [
  { slug: "all", label: "Villupuram & Puducherry" },
  { slug: "villupuram", label: "Villupuram District, TN" },
  { slug: "puducherry", label: "Puducherry District" },
];

export default function App() {
  const [page, setPage] = useState("dashboard");
  const [region, setRegion] = useState("all");
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [user, setUser] = useState(() => loadSavedUser());

  const [summary, setSummary] = useState(null);
  const [areas, setAreas] = useState([]);
  const [waterbodies, setWaterbodies] = useState([]);
  const [stations, setStations] = useState([]);
  const [reports, setReports] = useState([]);
  const [rainfall, setRainfall] = useState(null);
  const [sources, setSources] = useState([]);
  const [apiError, setApiError] = useState("");

  const regionLabel = REGION_OPTIONS.find((r) => r.slug === region)?.label || "Villupuram & Puducherry";

  const loadAll = useCallback(async () => {
    setApiError("");
    try {
      const [sum, ar, wb, st, rep, rf, src] = await Promise.all([
        api.dashboardSummary(region),
        api.areas(undefined, region),
        api.waterbodies({ region }),
        api.stations(undefined, region),
        api.publicReports(region),
        api.rainfall(undefined, region),
        api.sources(),
      ]);
      setSummary(sum && typeof sum === "object" && !Array.isArray(sum) ? sum : null);
      setAreas(Array.isArray(ar) ? ar : []);
      setWaterbodies(Array.isArray(wb) ? wb : []);
      setStations(Array.isArray(st) ? st : []);
      setReports(Array.isArray(rep) ? rep : []);
      setRainfall(rf && typeof rf === "object" && !Array.isArray(rf) ? rf : null);
      setSources(Array.isArray(src) ? src : []);
    } catch (err) {
      setApiError(`Could not reach AquaShare API: ${err.message}`);
    }
  }, [region]);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  function navigate(target) {
    setPage(target);
    setMobileMenuOpen(false);
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  const pendingBadge = summary?.reports?.pending_count || 0;

  return (
    <div className="app-shell">
      <div
        className={`sidebar-backdrop ${mobileMenuOpen ? "open" : ""}`}
        onClick={() => setMobileMenuOpen(false)}
      />

      <aside className={`sidebar ${mobileMenuOpen ? "open" : ""}`} aria-label="Primary navigation">
        <div className="sidebar-brand">
          <div className="brand-mark">
            <Droplets size={20} />
          </div>
          <div style={{ minWidth: 0 }}>
            <div className="brand-title">AquaShare</div>
            <div className="brand-subtitle">Villupuram · Puducherry</div>
          </div>
          <button
            className="mobile-menu-btn"
            style={{ marginLeft: "auto", background: "transparent", color: "#fff", borderColor: "rgba(255,255,255,0.25)" }}
            onClick={() => setMobileMenuOpen(false)}
            aria-label="Close navigation menu"
          >
            <X size={16} />
          </button>
        </div>

        <nav className="sidebar-nav">
          {NAV_ITEMS.map(({ id, label, icon: Icon }) => (
            <button
              key={id}
              className={`nav-item ${page === id ? "active" : ""}`}
              onClick={() => navigate(id)}
            >
              <span className="nav-item-left">
                <Icon size={17} />
                <span>{label}</span>
              </span>
              {id === "admin" && pendingBadge > 0 && (
                <span className="nav-badge" title={`${pendingBadge} pending report(s)`}>
                  {pendingBadge}
                </span>
              )}
            </button>
          ))}
        </nav>

        <div className="sidebar-footer">
          <div style={{ color: "rgba(255,255,255,0.9)", fontWeight: 500 }}>
            Every Drop Matters. Every Region Counts.
          </div>
          <div style={{ marginTop: 4 }}>MVP v1.1 · Multi-Region</div>
        </div>
      </aside>

      <div className="main-wrapper">
        <header className="topbar">
          <div className="topbar-left">
            <button
              className="mobile-menu-btn"
              onClick={() => setMobileMenuOpen(true)}
              aria-label="Open navigation menu"
            >
              <Menu size={18} />
            </button>
            <label className="district-pill" style={{ cursor: "pointer" }}>
              <MapPin size={14} color="#006971" />
              <select
                value={region}
                onChange={(e) => setRegion(e.target.value)}
                aria-label="Select region"
                style={{
                  border: 0,
                  background: "transparent",
                  fontFamily: "var(--font-sans)",
                  fontSize: 13,
                  fontWeight: 600,
                  color: "var(--text-primary)",
                  cursor: "pointer",
                  outline: "none",
                }}
              >
                {REGION_OPTIONS.map((opt) => (
                  <option key={opt.slug} value={opt.slug}>
                    {opt.label}
                  </option>
                ))}
              </select>
            </label>
          </div>

          <div className="topbar-right">
            <span className="sync-chip" style={{ background: "var(--fresh-green-tint)", color: "var(--fresh-green-dark)" }}>
              <span className="sync-dot" style={{ background: "var(--fresh-green)" }} />
              OSM GIS Active · Sample Monitoring
            </span>
            <button className="user-chip" onClick={() => navigate("admin")}>
              <span className="user-avatar">
                {user ? user.username.slice(0, 2).toUpperCase() : "PV"}
              </span>
              <span className="user-meta">
                <div className="user-name">{user ? user.full_name || user.username : "Public Visitor"}</div>
                <div className="user-role">{user ? user.role : "Sign in for Admin"}</div>
              </span>
            </button>
          </div>
        </header>

        <main className="content">
          {apiError && (
            <div className="banner banner-red">
              <span>{apiError}</span>
              <button className="btn btn-sm btn-secondary" onClick={loadAll}>
                Retry
              </button>
            </div>
          )}

          {page === "dashboard" && (
            <DashboardPage
              summary={summary}
              regionLabel={regionLabel}
              areas={areas}
              waterbodies={waterbodies}
              stations={stations}
              reports={reports}
              rainfall={rainfall}
              onNavigate={navigate}
            />
          )}
          {page === "map" && (
            <MapPage
              regionLabel={regionLabel}
              areas={areas}
              waterbodies={waterbodies}
              stations={stations}
              reports={reports}
            />
          )}
          {page === "monitoring" && <MonitoringPage stations={stations} />}
          {page === "satellite" && <SatellitePage waterbodies={waterbodies} />}
          {(page === "report" || page === "track") && (
            <ReportPage key={page} mode={page === "track" ? "track" : "submit"} onSubmitted={loadAll} />
          )}
          {page === "drought" && <DroughtPage user={user} onNavigate={navigate} />}
          {page === "allocation" && <AllocationPage user={user} onNavigate={navigate} />}
          {page === "sources" && <SourcesPage sources={sources} />}
          {page === "admin" && (
            <AdminPage user={user} onAuthChange={setUser} onDataChange={loadAll} />
          )}
        </main>
      </div>
    </div>
  );
}
