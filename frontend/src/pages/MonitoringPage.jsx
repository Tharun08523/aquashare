import React, { useEffect, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Info } from "lucide-react";
import { api } from "../services/api.js";
import { DataTypeBadge } from "../components/DataTypeBadge.jsx";

export default function MonitoringPage({ stations }) {
  const rainStations = stations.filter((s) => s.station_type === "rainfall");
  const gwStations = stations.filter((s) => s.station_type === "groundwater");

  const [rainStationId, setRainStationId] = useState(rainStations[0]?.id || "");
  const [gwStationId, setGwStationId] = useState(gwStations[0]?.id || "");
  const [rainData, setRainData] = useState(null);
  const [gwData, setGwData] = useState(null);

  useEffect(() => {
    if (!rainStationId && rainStations[0]) setRainStationId(rainStations[0].id);
  }, [rainStations, rainStationId]);

  useEffect(() => {
    if (!gwStationId && gwStations[0]) setGwStationId(gwStations[0].id);
  }, [gwStations, gwStationId]);

  useEffect(() => {
    if (rainStationId) {
      api.rainfall(rainStationId).then(setRainData).catch(() => setRainData(null));
    }
  }, [rainStationId]);

  useEffect(() => {
    if (gwStationId) {
      api.groundwater(gwStationId).then(setGwData).catch(() => setGwData(null));
    }
  }, [gwStationId]);

  const rainChart = (rainData?.observations || []).map((r) => ({
    date: r.observed_on.slice(0, 7),
    rainfall_mm: r.rainfall_mm,
    normal_mm: r.normal_mm,
  }));

  const gwChart = (gwData?.observations || []).map((g) => ({
    date: g.observed_on,
    depth_mbgl: g.depth_mbgl,
  }));

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>Rainfall &amp; Groundwater Monitoring</h1>
          <p className="page-subtitle">
            Station-level observations with visible gaps (missing values are never filled with zero)
            and BR-04 5-year same-season groundwater trend checks.
          </p>
        </div>
      </div>

      {/* Rainfall section */}
      <div className="card" style={{ marginBottom: 20 }}>
        <div className="card-header">
          <div>
            <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
              <h2 className="card-title">Rainfall Observations (mm)</h2>
              <DataTypeBadge type="sample" />
            </div>
            <p className="card-subtitle">
              Observed vs normal rainfall. Departure is calculated only on paired records.
            </p>
          </div>
          <select
            value={rainStationId}
            onChange={(e) => setRainStationId(e.target.value)}
            aria-label="Select rainfall station"
            style={{
              padding: "7px 10px",
              borderRadius: 6,
              border: "1px solid var(--border-strong)",
              background: "#fff",
              fontSize: 13,
            }}
          >
            {rainStations.length === 0 && <option value="">No stations</option>}
            {rainStations.map((s) => (
              <option key={s.id} value={s.id}>{s.name}</option>
            ))}
          </select>
        </div>

        {rainData?.missing_count > 0 && (
          <div className="banner banner-amber">
            <div className="banner-left">
              <Info size={16} />
              <span>
                <strong>{rainData.missing_count} missing observation(s)</strong> recorded as{" "}
                <span className="mono">null</span> — shown as gaps and never silently replaced with
                zero (FR-33).
              </span>
            </div>
          </div>
        )}

        {rainChart.length === 0 ? (
          <div className="empty-state">No rainfall observations for this station.</div>
        ) : (
          <div style={{ width: "100%", height: 280 }}>
            <ResponsiveContainer>
              <BarChart data={rainChart} margin={{ top: 10, right: 12, left: -12, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E6ECF1" />
                <XAxis dataKey="date" tick={{ fontSize: 12 }} />
                <YAxis unit=" mm" tick={{ fontSize: 12 }} />
                <Tooltip />
                <Bar dataKey="rainfall_mm" name="Observed (mm)" fill="#00A6B2" radius={[4, 4, 0, 0]} />
                <Bar dataKey="normal_mm" name="Normal (mm)" fill="#D3DAE4" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        )}

        {rainData?.departure && (
          <div className="banner banner-info" style={{ marginTop: 14, marginBottom: 0 }}>
            <span>
              <strong>Period Departure:</strong> {rainData.departure.value}% ({rainData.departure.category})
              — <em>{rainData.departure.disclaimer}</em>
            </span>
          </div>
        )}
      </div>

      {/* Groundwater section */}
      <div className="card">
        <div className="card-header">
          <div style={{ flex: "1 1 260px" }}>
            <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
              <h2 className="card-title">Groundwater Depth (mbgl)</h2>
              <DataTypeBadge type="simulated" />
            </div>
            <p className="card-subtitle">
              Measured in metres below ground level (mbgl): <strong>larger number = LOWER water table</strong>.
              Axis is inverted visually so downward = deeper/lower table.
            </p>
          </div>
          <select
            value={gwStationId}
            onChange={(e) => setGwStationId(e.target.value)}
            aria-label="Select groundwater station"
            style={{
              padding: "7px 10px",
              borderRadius: 6,
              border: "1px solid var(--border-strong)",
              background: "#fff",
              fontSize: 13,
              flexShrink: 0,
              maxWidth: "100%",
            }}
          >
            {gwStations.length === 0 && <option value="">No stations</option>}
            {gwStations.map((s) => (
              <option key={s.id} value={s.id}>{s.name}</option>
            ))}
          </select>
        </div>

        {gwData?.trend && (
          <div
            className={`banner ${
              gwData.trend.eligible
                ? gwData.trend.trend === "declining"
                  ? "banner-red"
                  : "banner-green"
                : "banner-amber"
            }`}
          >
            <div className="banner-left">
              <Info size={16} />
              <span>
                <strong>BR-04 Trend Evaluation:</strong> {gwData.trend.message}
              </span>
            </div>
          </div>
        )}

        {gwChart.length === 0 ? (
          <div className="empty-state">No groundwater observations for this station.</div>
        ) : (
          <div style={{ width: "100%", height: 280 }}>
            <ResponsiveContainer>
              <LineChart data={gwChart} margin={{ top: 10, right: 16, left: -12, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E6ECF1" />
                <XAxis dataKey="date" tick={{ fontSize: 12 }} />
                <YAxis reversed unit=" m" tick={{ fontSize: 12 }} />
                <Tooltip />
                <Line
                  type="monotone"
                  dataKey="depth_mbgl"
                  name="Depth (mbgl)"
                  stroke="#063B5C"
                  strokeWidth={2.5}
                  dot={{ r: 4 }}
                  connectNulls={false}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        )}
      </div>
    </div>
  );
}
