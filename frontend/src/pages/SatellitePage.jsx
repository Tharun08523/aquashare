import React, { useEffect, useState } from "react";
import { AlertTriangle, Info } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api } from "../services/api.js";
import { DataTypeBadge, StatusBadge } from "../components/DataTypeBadge.jsx";

export default function SatellitePage({ waterbodies }) {
  const [wbId, setWbId] = useState(waterbodies[0]?.id || "");
  const [extent, setExtent] = useState(null);

  useEffect(() => {
    if (!wbId && waterbodies[0]) setWbId(waterbodies[0].id);
  }, [waterbodies, wbId]);

  useEffect(() => {
    if (wbId) {
      api.waterbodyExtent(wbId).then(setExtent).catch(() => setExtent(null));
    }
  }, [wbId]);

  const chartData = (extent?.observations || []).map((o) => ({
    date: o.acquired_on,
    water_area_ha: o.water_area_ha,
    quality_flag: o.quality_flag,
  }));

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>Satellite Surface-Water Comparison</h1>
          <p className="page-subtitle">
            Compare dated NDWI / MNDWI surface water-spread estimates (hectares) while warning about
            or excluding cloud-affected scenes.
          </p>
        </div>
        <select
          value={wbId}
          onChange={(e) => setWbId(e.target.value)}
          aria-label="Select waterbody"
          style={{
            padding: "8px 12px",
            borderRadius: 6,
            border: "1px solid var(--border-strong)",
            background: "#fff",
            fontSize: 13.5,
          }}
        >
          {waterbodies.map((wb) => (
            <option key={wb.id} value={wb.id}>{wb.name || "Unnamed"}</option>
          ))}
        </select>
      </div>

      {/* Explicit FR-41 disclaimer */}
      <div className="banner banner-info">
        <div className="banner-left">
          <Info size={16} />
          <span>
            <strong>Important limitation (FR-41):</strong> Satellite results estimate{" "}
            <strong>surface water area (ha)</strong>, NOT water volume or depth.
          </span>
        </div>
      </div>

      {extent?.comparison && (
        <div className="grid-3">
          <div className="card">
            <div className="kpi-label">Clear Scene Baseline</div>
            <div className="kpi-value tabular" style={{ marginTop: 6 }}>
              {extent.comparison.from_area_ha} <span className="kpi-unit">ha</span>
            </div>
            <div className="kpi-footer"><span className="mono">{extent.comparison.from_date}</span></div>
          </div>
          <div className="card">
            <div className="kpi-label">Latest Clear Scene</div>
            <div className="kpi-value tabular" style={{ marginTop: 6 }}>
              {extent.comparison.to_area_ha} <span className="kpi-unit">ha</span>
            </div>
            <div className="kpi-footer"><span className="mono">{extent.comparison.to_date}</span></div>
          </div>
          <div className="card">
            <div className="kpi-label">Estimated Area Change</div>
            <div
              className="kpi-value tabular"
              style={{
                marginTop: 6,
                color: extent.comparison.change_ha < 0 ? "var(--critical-red-dark)" : "var(--fresh-green-dark)",
              }}
            >
              {extent.comparison.change_ha > 0 ? "+" : ""}
              {extent.comparison.change_ha} <span className="kpi-unit">ha ({extent.comparison.change_pct}%)</span>
            </div>
            <div className="kpi-footer">
              <span>{extent.comparison.excluded_cloud_count} cloud scene(s) excluded</span>
            </div>
          </div>
        </div>
      )}

      <div className="card" style={{ marginBottom: 20 }}>
        <div className="card-header">
          <div>
            <h2 className="card-title">Surface Water Spread Over Time</h2>
            <p className="card-subtitle">
              Blue bars = clear scenes. Red hatched/highlighted bars = cloud-affected scenes (FR-40 warning).
            </p>
          </div>
          <DataTypeBadge type="simulated" />
        </div>
        {chartData.length === 0 ? (
          <div className="empty-state">
            No processed satellite observations available for this waterbody yet.
          </div>
        ) : (
          <div style={{ width: "100%", height: 280 }}>
            <ResponsiveContainer>
              <BarChart data={chartData} margin={{ top: 10, right: 12, left: -12, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E6ECF1" />
                <XAxis dataKey="date" tick={{ fontSize: 12 }} />
                <YAxis unit=" ha" tick={{ fontSize: 12 }} />
                <Tooltip />
                <Bar dataKey="water_area_ha" name="Est. Surface Area (ha)" radius={[4, 4, 0, 0]}>
                  {chartData.map((entry, idx) => (
                    <Cell
                      key={idx}
                      fill={entry.quality_flag === "clear" ? "#00A6B2" : "#DC5353"}
                    />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        )}
      </div>

      {extent?.observations?.length > 0 && (
        <div className="card">
          <h2 className="card-title" style={{ marginBottom: 12 }}>Scene Metadata &amp; Quality Flags</h2>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Acquired</th>
                  <th>Sensor</th>
                  <th>Res.</th>
                  <th>Cloud %</th>
                  <th>Est. Area (ha)</th>
                  <th>Method</th>
                  <th>Quality</th>
                  <th>Notes</th>
                </tr>
              </thead>
              <tbody>
                {extent.observations.map((o) => (
                  <tr key={o.id}>
                    <td className="mono">{o.acquired_on}</td>
                    <td>{o.sensor}</td>
                    <td className="tabular">{o.resolution_m} m</td>
                    <td className="tabular">{o.cloud_percent != null ? `${o.cloud_percent}%` : "—"}</td>
                    <td className="tabular">{o.water_area_ha != null ? o.water_area_ha : "—"}</td>
                    <td>{o.method}</td>
                    <td><StatusBadge status={o.quality_flag} /></td>
                    <td style={{ fontSize: 12 }}>
                      {o.warning && (
                        <span style={{ color: "var(--critical-red-dark)", fontWeight: 600, display: "inline-flex", alignItems: "center", gap: 4 }}>
                          <AlertTriangle size={12} /> {o.warning}
                        </span>
                      )}{" "}
                      {o.notes}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
