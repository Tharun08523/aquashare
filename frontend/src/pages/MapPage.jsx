import React, { useMemo, useState } from "react";
import { Layers, Search } from "lucide-react";
import { DataTypeBadge } from "../components/DataTypeBadge.jsx";
import WaterMapCanvas from "../components/WaterMapCanvas.jsx";

export default function MapPage({ regionLabel = "Villupuram & Puducherry", areas, waterbodies, stations, reports }) {
  const [search, setSearch] = useState("");
  const [typeFilter, setTypeFilter] = useState("all");
  const [selected, setSelected] = useState(null);
  const [layers, setLayers] = useState({
    boundary: true,
    surface: true,
    stations: true,
    reports: true,
  });

  const filteredWaterbodies = useMemo(() => {
    const safeList = Array.isArray(waterbodies) ? waterbodies : [];
    return safeList.filter((wb) => {
      const matchType = typeFilter === "all" || wb.type === typeFilter;
      const matchSearch =
        !search.trim() ||
        (wb.name || "Unnamed").toLowerCase().includes(search.trim().toLowerCase());
      return matchType && matchSearch;
    });
  }, [waterbodies, typeFilter, search]);

  const toggleLayer = (key) => setLayers((prev) => ({ ...prev, [key]: !prev[key] }));

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>{regionLabel} — Interactive GIS Water Map</h1>
          <p className="page-subtitle">
            Real OpenStreetMap district boundaries and named waterbody polygons (ODbL 1.0), plus
            monitoring stations and verified community reports.
          </p>
        </div>
        <DataTypeBadge type="actual" />
      </div>

      <div className="card" style={{ marginBottom: 18 }}>
        <div
          style={{
            display: "flex",
            flexWrap: "wrap",
            gap: 12,
            alignItems: "center",
            justifyContent: "space-between",
            marginBottom: 14,
          }}
        >
          <div style={{ display: "flex", gap: 10, flexWrap: "wrap", alignItems: "center" }}>
            <div style={{ position: "relative" }}>
              <Search
                size={14}
                style={{
                  position: "absolute",
                  left: 10,
                  top: "50%",
                  transform: "translateY(-50%)",
                  color: "var(--text-muted)",
                }}
              />
              <input
                type="text"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search waterbody name..."
                aria-label="Search waterbody name"
                style={{
                  padding: "7px 10px 7px 30px",
                  border: "1px solid var(--border-strong)",
                  borderRadius: 6,
                  fontSize: 13,
                  minWidth: 220,
                }}
              />
            </div>

            <select
              value={typeFilter}
              onChange={(e) => setTypeFilter(e.target.value)}
              aria-label="Filter by waterbody type"
              style={{
                padding: "7px 10px",
                border: "1px solid var(--border-strong)",
                borderRadius: 6,
                fontSize: 13,
                background: "#fff",
              }}
            >
              <option value="all">All types</option>
              <option value="lake">Lakes</option>
              <option value="tank">Tanks</option>
              <option value="reservoir">Reservoirs</option>
              <option value="pond">Ponds</option>
            </select>
          </div>

          <div style={{ display: "flex", gap: 6, flexWrap: "wrap", alignItems: "center" }}>
            <Layers size={14} color="#42474E" />
            {[
              ["boundary", "District Boundary"],
              ["surface", "Waterbodies"],
              ["stations", "Stations"],
              ["reports", "Verified Reports"],
            ].map(([key, label]) => (
              <button
                key={key}
                type="button"
                className={`pill-btn ${layers[key] ? "active" : ""}`}
                onClick={() => toggleLayer(key)}
              >
                {label}
              </button>
            ))}
          </div>
        </div>

        <WaterMapCanvas
          areas={areas}
          waterbodies={filteredWaterbodies}
          stations={stations}
          reports={reports}
          layers={layers}
          large
          onSelectFeature={setSelected}
        />

        {selected && (
          <div className="banner banner-info" style={{ marginTop: 14, marginBottom: 0 }}>
            <div>
              <strong>{selected.name || "Unnamed"}</strong> · Type: {selected.type} · Area:{" "}
              {selected.area_ha != null ? `${selected.area_ha} ha` : "Not recorded"} · Source:{" "}
              {selected.source_title} ({selected.data_type}) · Date: {selected.observed_on || "—"}
            </div>
            <button className="btn btn-sm btn-secondary" onClick={() => setSelected(null)}>
              Dismiss
            </button>
          </div>
        )}
      </div>

      {/* Fallback Table (NFR-18: stored data remains viewable even if map tiles fail) */}
      <div className="card">
        <div className="card-header">
          <div>
            <h2 className="card-title">Waterbody Attribute Table ({filteredWaterbodies.length})</h2>
            <p className="card-subtitle">
              Always accessible even if external map tile services are unavailable (NFR-18).
            </p>
          </div>
        </div>
        {filteredWaterbodies.length === 0 ? (
          <div className="empty-state">No waterbodies match the current filter.</div>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Name</th>
                  <th>Type</th>
                  <th>Area (ha)</th>
                  <th>Locality</th>
                  <th>Observed On</th>
                  <th>Source</th>
                  <th>Data Type</th>
                </tr>
              </thead>
              <tbody>
                {filteredWaterbodies.map((wb) => (
                  <tr key={wb.id}>
                    <td><strong>{wb.name || "Unnamed"}</strong></td>
                    <td style={{ textTransform: "capitalize" }}>{wb.type}</td>
                    <td className="tabular">{wb.area_ha != null ? wb.area_ha : "—"}</td>
                    <td>{wb.area_name || "—"}</td>
                    <td className="mono">{wb.observed_on || "—"}</td>
                    <td>{wb.source_title}</td>
                    <td><DataTypeBadge type={wb.data_type} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
