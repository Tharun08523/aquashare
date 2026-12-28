import React from "react";
import { DataTypeBadge } from "../components/DataTypeBadge.jsx";

export default function SourcesPage({ sources }) {
  return (
    <div>
      <div className="page-header">
        <div>
          <h1>Data Sources, Provenance &amp; Disclaimers</h1>
          <p className="page-subtitle">
            Every dataset loaded into AquaShare is registered with its publisher, licence,
            observation period, download date, CRS, and data type (actual, sample, or simulated).
          </p>
        </div>
      </div>

      <div className="card" style={{ marginBottom: 20 }}>
        <h2 className="card-title" style={{ marginBottom: 12 }}>
          Source Register ({sources.length})
        </h2>
        {sources.length === 0 ? (
          <div className="empty-state">No data sources registered yet.</div>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Title</th>
                  <th>Publisher</th>
                  <th>Type</th>
                  <th>Licence</th>
                  <th>Observed Period</th>
                  <th>CRS</th>
                  <th>Notes</th>
                </tr>
              </thead>
              <tbody>
                {sources.map((s) => (
                  <tr key={s.id}>
                    <td>
                      <strong>{s.title}</strong>
                      {s.url && (
                        <div className="mono" style={{ fontSize: 11, color: "var(--aqua-blue-dark)", marginTop: 2 }}>
                          {s.url}
                        </div>
                      )}
                    </td>
                    <td>{s.publisher}</td>
                    <td><DataTypeBadge type={s.data_type} /></td>
                    <td style={{ fontSize: 12 }}>{s.licence}</td>
                    <td className="mono" style={{ fontSize: 11.5 }}>
                      {s.observed_from || "—"} → {s.observed_to || "—"}
                    </td>
                    <td className="mono">{s.crs || "EPSG:4326"}</td>
                    <td style={{ fontSize: 12, color: "var(--text-secondary)" }}>{s.notes || "—"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <div className="grid-2">
        <div className="card">
          <h2 className="card-title" style={{ marginBottom: 8 }}>Data Honesty Commitment</h2>
          <ul style={{ margin: 0, paddingLeft: 18, color: "var(--text-secondary)", lineHeight: 1.7 }}>
            <li>No fabricated waterbody coordinates, rainfall, groundwater, or population figures are presented as actual data.</li>
            <li>Sample and simulated records are labelled visibly everywhere and never mixed into totals of actual data (BR-05).</li>
            <li>Missing values are stored as <span className="mono">null</span> and displayed as gaps, never replaced with zero.</li>
            <li>Older datasets covering pre-2019 Villupuram must be filtered to exclude Kallakurichi district.</li>
          </ul>
        </div>

        <div className="card">
          <h2 className="card-title" style={{ marginBottom: 8 }}>Scope &amp; Safety Disclaimers</h2>
          <ul style={{ margin: 0, paddingLeft: 18, color: "var(--text-secondary)", lineHeight: 1.7 }}>
            <li>Drought results are transparent <strong>indicators</strong>, not forecasts or official government declarations.</li>
            <li>Satellite water-spread outputs estimate <strong>surface area (ha)</strong>, not water volume.</li>
            <li>Fair-distribution outputs are <strong>advisory suggestions</strong> requiring human review before action.</li>
            <li>AquaShare never controls pumps, valves, sluices, or physical water infrastructure.</li>
          </ul>
        </div>
      </div>
    </div>
  );
}
