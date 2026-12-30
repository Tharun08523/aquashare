import React from "react";
import {
  AlertTriangle,
  ArrowRight,
  Droplets,
  Info,
  MapPin,
  Plus,
  Scale,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { DataTypeBadge, StatusBadge } from "../components/DataTypeBadge.jsx";
import WaterMapCanvas from "../components/WaterMapCanvas.jsx";

export default function DashboardPage({
  summary,
  regionLabel = "Villupuram & Puducherry",
  areas,
  waterbodies,
  stations,
  reports,
  rainfall,
  onNavigate,
}) {
  const wb = summary?.waterbodies;
  const rf = summary?.rainfall;
  const gw = summary?.groundwater;
  const rep = summary?.reports;
  const safeReports = Array.isArray(reports) ? reports : [];
  const safeRainObs = Array.isArray(rainfall?.observations) ? rainfall.observations : [];

  const chartData = safeRainObs
    .filter((o) => o.station_id === (safeRainObs[0]?.station_id || -1))
    .map((o) => ({
      month: (o.observed_on || "").slice(0, 7),
      observed: o.rainfall_mm, // null stays null so Recharts leaves a visible gap
      normal: o.normal_mm,
    }));

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>{regionLabel} — Water Intelligence Overview</h1>
          <p className="page-subtitle">
            Real OpenStreetMap district boundaries and named waterbody polygons paired with
            labelled sample/simulated rainfall, groundwater, and community observations.
          </p>
        </div>
        <div className="header-actions">
          <button className="btn btn-secondary" onClick={() => onNavigate("map")}>
            <MapPin size={15} />
            Explore GIS Map
          </button>
          <button className="btn btn-primary" onClick={() => onNavigate("report")}>
            <Plus size={15} />
            Submit Report
          </button>
        </div>
      </div>

      <div className="banner banner-info" role="status">
        <div className="banner-left">
          <Info size={18} />
          <span>
            <strong>Data Provenance:</strong> District boundaries &amp; named waterbody polygons are{" "}
            <strong>actual OpenStreetMap (ODbL 1.0)</strong> layers. Rainfall, groundwater, and
            satellite series are <strong>Sample / Simulated</strong> awaiting official IMD, CGWB &amp;
            TNGIS/Puducherry PWD imports.
          </span>
        </div>
        <span className="badge badge-actual">Actual GIS · Sample Metrics</span>
      </div>

      {!summary?.has_any_data && (
        <div className="banner banner-info">
          <div className="banner-left">
            <Info size={18} />
            <span>
              <strong>No data available yet.</strong> Import verified datasets in the Admin module
              to populate district summaries.
            </span>
          </div>
        </div>
      )}

      {/* 4 KPI Cards (FR-01 to FR-07) */}
      <div className="grid-4">
        <div className="card card-interactive">
          <div className="kpi-top">
            <span className="kpi-label">Mapped Waterbodies</span>
            <DataTypeBadge type={wb?.data_types?.includes("actual") ? "actual" : "sample"} />
          </div>
          <div className="kpi-value-row tabular">
            <span className="kpi-value">{wb ? wb.total : "No data"}</span>
            <span className="kpi-unit">features</span>
          </div>
          <div className="kpi-note">
            {wb
              ? `Actual: ${wb.actual_count} · Sample/Sim: ${wb.sample_or_simulated_count}`
              : "No records loaded"}
          </div>
          <div className="kpi-footer">
            <span>{wb?.actual_count > 0 ? "OpenStreetMap (ODbL)" : "Sample GIS Register"}</span>
            <span className="mono">{wb?.last_updated || "—"}</span>
          </div>
        </div>

        <div className="card card-interactive">
          <div className="kpi-top">
            <span className="kpi-label">Groundwater Level</span>
            <DataTypeBadge type={gw?.data_types?.[0] || "simulated"} />
          </div>
          <div className="kpi-value-row tabular">
            <span className="kpi-value">
              {gw?.latest_avg_depth_mbgl != null ? gw.latest_avg_depth_mbgl : "No data"}
            </span>
            <span className="kpi-unit">m bgl (avg)</span>
          </div>
          <div className="kpi-note">
            {gw?.observation_count
              ? `${gw.observation_count} observations · larger = lower table`
              : "No records loaded"}
          </div>
          <div className="kpi-footer">
            <span>{gw?.date_from ? `${gw.date_from} → ${gw.date_to}` : "No range"}</span>
            <span className="mono">{gw?.date_to || "—"}</span>
          </div>
        </div>

        <div className="card card-interactive">
          <div className="kpi-top">
            <span className="kpi-label">Rainfall Status</span>
            <DataTypeBadge type={rf?.data_types?.[0] || "sample"} />
          </div>
          <div className="kpi-value-row tabular">
            <span className="kpi-value">
              {rf?.summary?.total_mm != null ? rf.summary.total_mm : "No data"}
            </span>
            <span className="kpi-unit">mm total</span>
          </div>
          <div className="kpi-note">
            {rf?.observation_count
              ? `${rf.observation_count} observations${
                  rf.summary?.departure_pct != null
                    ? ` · ${rf.summary.departure_pct}% vs normal`
                    : ""
                }`
              : "No records loaded"}
          </div>
          <div className="kpi-footer">
            <span>{rf?.date_from ? `${rf.date_from} → ${rf.date_to}` : "No range"}</span>
            <span className="mono">{rf?.date_to || "—"}</span>
          </div>
        </div>

        <div className="card card-interactive">
          <div className="kpi-top">
            <span className="kpi-label">Community Reports</span>
            <span className="badge badge-neutral">Live DB</span>
          </div>
          <div className="kpi-value-row tabular">
            <span className="kpi-value">{rep ? rep.verified_count : 0}</span>
            <span className="kpi-unit">verified</span>
          </div>
          <div className="kpi-note">
            Pending review: <strong>{rep ? rep.pending_count : 0}</strong> · Resolved:{" "}
            <strong>{rep ? rep.resolved_count : 0}</strong>
          </div>
          <div className="kpi-footer">
            <span>Private fields protected</span>
            <button
              className="btn btn-sm btn-secondary"
              style={{ padding: "2px 8px" }}
              onClick={() => onNavigate("admin")}
            >
              Queue
            </button>
          </div>
        </div>
      </div>

      {/* Main asymmetric row: GIS Map + Rainfall Trend */}
      <div className="grid-asymmetric">
        <div className="card">
          <div className="card-header">
            <div>
              <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
                <h2 className="card-title">{regionLabel} GIS Water Map</h2>
                <DataTypeBadge type="actual" />
              </div>
              <p className="card-subtitle">
                Real OpenStreetMap boundaries &amp; named waterbody polygons (Kazhuveli Eri,
                Marakkanam Lake, Usteri Lake, Bahour Lake &amp; more).
              </p>
            </div>
            <button className="btn btn-sm btn-secondary" onClick={() => onNavigate("map")}>
              Full Map <ArrowRight size={13} />
            </button>
          </div>
          <WaterMapCanvas
            areas={areas}
            waterbodies={waterbodies}
            stations={stations}
            reports={reports}
            layers={{ surface: true, stations: true, reports: true, boundary: true }}
          />
        </div>

        <div className="card">
          <div className="card-header">
            <div>
              <h2 className="card-title">Rainfall vs Normal (Sample)</h2>
              <p className="card-subtitle">
                Missing months remain blank (gaps are never silently filled).
              </p>
            </div>
            <button className="btn btn-sm btn-secondary" onClick={() => onNavigate("monitoring")}>
              Details
            </button>
          </div>
          {chartData.length === 0 ? (
            <div className="empty-state">No rainfall observations available.</div>
          ) : (
            <div style={{ width: "100%", height: 290 }}>
              <ResponsiveContainer>
                <BarChart data={chartData} margin={{ top: 18, right: 12, left: -8, bottom: 4 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E6ECF1" />
                  <XAxis dataKey="month" tick={{ fontSize: 11, fill: "#42474E" }} />
                  <YAxis
                    tick={{ fontSize: 11, fill: "#42474E" }}
                    unit=" mm"
                    domain={[0, (dataMax) => Math.ceil((dataMax * 1.15) / 50) * 50]}
                  />
                  <Tooltip />
                  <Bar dataKey="observed" name="Observed (mm)" fill="#00A6B2" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="normal" name="Normal (mm)" fill="#D3DAE4" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
          <div className="kpi-footer" style={{ marginTop: 12 }}>
            <span style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
              <Droplets size={13} color="#00A6B2" />
              Sample rain gauge (gap on 2026-09)
            </span>
            <DataTypeBadge type="sample" />
          </div>
        </div>
      </div>

      {/* Bottom row: Verified Reports + Satellite Notice */}
      <div className="grid-2">
        <div className="card">
          <div className="card-header">
            <div>
              <h2 className="card-title">Verified Community Reports</h2>
              <p className="card-subtitle">
                Publicly visible with approximate locality only; personal details are hidden.
              </p>
            </div>
            <button className="btn btn-sm btn-secondary" onClick={() => onNavigate("track")}>
              Track a Report
            </button>
          </div>
          {safeReports.length === 0 ? (
            <div className="empty-state">No verified reports published yet.</div>
          ) : (
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Locality</th>
                    <th>Category</th>
                    <th>Date</th>
                    <th>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {safeReports.slice(0, 5).map((r) => (
                    <tr key={r.id}>
                      <td><strong>{r.area_text}</strong></td>
                      <td>{r.category}</td>
                      <td className="mono">{r.shortage_date}</td>
                      <td><StatusBadge status={r.status} /></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>

        <div className="card">
          <div className="card-header">
            <div>
              <h2 className="card-title">Monitoring &amp; Analysis Highlights</h2>
              <p className="card-subtitle">
                Rule-based indicators and satellite checks — never official declarations.
              </p>
            </div>
            <button className="btn btn-sm btn-secondary" onClick={() => onNavigate("drought")}>
              Drought Panel
            </button>
          </div>
          <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
            <div className="banner banner-amber" style={{ marginBottom: 0 }}>
              <div className="banner-left">
                <AlertTriangle size={16} />
                <span>
                  <strong>{summary?.satellite?.cloud_affected_count || 0}</strong> satellite scene(s)
                  flagged as cloud-affected and excluded from surface-area change totals.
                </span>
              </div>
              <button className="btn btn-sm btn-secondary" onClick={() => onNavigate("satellite")}>
                Inspect
              </button>
            </div>
            <div className="banner banner-info" style={{ marginBottom: 0 }}>
              <div className="banner-left">
                <Info size={16} />
                <span>
                  Drought indicators (meteorological, agricultural, hydrological) are reported{" "}
                  <strong>separately</strong> with formula, thresholds, and uncertainty visible.
                </span>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Advisory Strip (FR-50, FR-51) */}
      <div
        className="card"
        style={{
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          gap: 16,
          flexWrap: "wrap",
          borderLeft: "4px solid #063B5C",
        }}
      >
        <div style={{ display: "flex", alignItems: "flex-start", gap: 12 }}>
          <Scale size={20} color="#063B5C" style={{ marginTop: 2, flexShrink: 0 }} />
          <div>
            <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
              <strong style={{ fontSize: 15 }}>Fair-Distribution Decision Support</strong>
              <StatusBadge status="pending_review" />
            </div>
            <p style={{ margin: "4px 0 0", fontSize: 13, color: "var(--text-secondary)" }}>
              Essential drinking-water needs (55 LPCD editable starting norm) are prioritised first.
              Suggestions are transparent, advisory-only, and never control pumps or valves.
            </p>
          </div>
        </div>
        <button className="btn btn-primary" onClick={() => onNavigate("allocation")}>
          Review Allocation
        </button>
      </div>
    </div>
  );
}
