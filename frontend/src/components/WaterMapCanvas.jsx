import React, { useEffect, useRef, useState } from "react";
import L from "leaflet";

/**
 * Interactive Leaflet GIS Map for Villupuram District (FR-08 to FR-14, NFR-18).
 * Renders imported GeoJSON polygons/points, district boundary, monitoring stations,
 * and verified community reports with full attribution.
 */
export default function WaterMapCanvas({
  areas = [],
  waterbodies = [],
  stations = [],
  reports = [],
  layers = { surface: true, stations: true, reports: false, boundary: true },
  large = false,
  onSelectFeature,
}) {
  const containerRef = useRef(null);
  const mapRef = useRef(null);
  const layerGroupRef = useRef(null);
  const [tileError, setTileError] = useState(false);

  useEffect(() => {
    if (!containerRef.current || mapRef.current) return;

    const map = L.map(containerRef.current, {
      center: [12.06, 79.52],
      zoom: 10,
      scrollWheelZoom: false,
    });

    const tiles = L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      attribution:
        '&copy; <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noreferrer">OpenStreetMap</a> contributors | AquaShare',
      maxZoom: 18,
    });
    tiles.on("tileerror", () => setTileError(true));
    tiles.addTo(map);

    layerGroupRef.current = L.layerGroup().addTo(map);
    mapRef.current = map;

    return () => {
      map.remove();
      mapRef.current = null;
      layerGroupRef.current = null;
    };
  }, []);

  useEffect(() => {
    const map = mapRef.current;
    const group = layerGroupRef.current;
    if (!map || !group) return;
    group.clearLayers();

    const bounds = [];

    if (layers.boundary) {
      areas
        .filter((a) => a.level === "district" && a.geometry)
        .forEach((a) => {
          const poly = L.geoJSON(a.geometry, {
            style: {
              color: "#063B5C",
              weight: 2,
              dashArray: "6 5",
              fillColor: "#00A6B2",
              fillOpacity: 0.06,
            },
          });
          poly.bindPopup(
            `<strong>${a.name}</strong><br/><span>Source: ${a.source_title} (${a.data_type})</span>`
          );
          poly.addTo(group);
          bounds.push(poly.getBounds());
        });
    }

    if (layers.surface) {
      waterbodies.forEach((wb) => {
        if (!wb.geometry) return;
        const color =
          wb.type === "lake" ? "#063B5C" : wb.type === "reservoir" ? "#006971" : "#00A6B2";
        const geo = L.geoJSON(wb.geometry, {
          style: {
            color,
            weight: 2,
            fillColor: "#00A6B2",
            fillOpacity: 0.35,
          },
          pointToLayer: (_feat, latlng) =>
            L.circleMarker(latlng, {
              radius: 7,
              fillColor: color,
              color: "#FFFFFF",
              weight: 2,
              fillOpacity: 0.9,
            }),
        });
        const areaText = wb.area_ha != null ? `${wb.area_ha} ha` : "Not recorded";
        geo.bindPopup(
          `<div style="min-width:190px">
            <strong>${wb.name || "Unnamed"}</strong><br/>
            <span>Type: ${wb.type}</span><br/>
            <span>Area: ${areaText}</span><br/>
            <span>Date: ${wb.observed_on || "No date"}</span><br/>
            <span>Source: ${wb.source_title}</span><br/>
            <em>(${wb.data_type} data)</em>
          </div>`
        );
        geo.on("click", () => {
          if (onSelectFeature) onSelectFeature(wb);
        });
        geo.addTo(group);
        try {
          bounds.push(geo.getBounds());
        } catch {
          // ignore empty bounds
        }
      });
    }

    if (layers.stations) {
      stations.forEach((s) => {
        const isRain = s.station_type === "rainfall";
        const marker = L.circleMarker([s.latitude, s.longitude], {
          radius: 6,
          fillColor: isRain ? "#36B37E" : "#F4B942",
          color: "#063B5C",
          weight: 1.5,
          fillOpacity: 0.95,
        });
        marker.bindPopup(
          `<strong>${s.name}</strong><br/>
           <span>Type: ${s.station_type}</span><br/>
           <span>Code: ${s.code}</span><br/>
           <span>Source: ${s.source_title} (${s.data_type})</span>`
        );
        marker.addTo(group);
      });
    }

    if (layers.reports) {
      reports.forEach((r) => {
        if (r.approx_latitude == null || r.approx_longitude == null) return;
        const marker = L.circleMarker([r.approx_latitude, r.approx_longitude], {
          radius: 7,
          fillColor: "#DC5353",
          color: "#FFFFFF",
          weight: 2,
          fillOpacity: 0.9,
        });
        marker.bindPopup(
          `<strong>Verified Report</strong><br/>
           <span>${r.area_text}</span><br/>
           <span>Category: ${r.category}</span><br/>
           <span>Date: ${r.shortage_date}</span><br/>
           <em>Approximate location only (privacy protected)</em>`
        );
        marker.addTo(group);
      });
    }

    if (bounds.length > 0) {
      try {
        const combined = bounds.reduce((acc, b) => acc.extend(b), L.latLngBounds(bounds[0]));
        if (combined.isValid()) {
          map.fitBounds(combined, { padding: [24, 24], maxZoom: 12 });
        }
      } catch {
        // fallback stays centered on Villupuram
      }
    }
  }, [areas, waterbodies, stations, reports, layers, onSelectFeature]);

  return (
    <div>
      {tileError && (
        <div className="banner banner-amber" style={{ marginBottom: 10 }}>
          <span>
            External OpenStreetMap tiles could not be loaded (offline or blocked). Stored GeoJSON
            features and the waterbody table below remain available.
          </span>
        </div>
      )}
      <div
        ref={containerRef}
        className={`map-box ${large ? "map-box-lg" : ""}`}
        aria-label="Villupuram District interactive water map"
      />
      <div
        style={{
          display: "flex",
          flexWrap: "wrap",
          gap: 14,
          marginTop: 10,
          fontSize: 12,
          color: "var(--text-secondary)",
        }}
      >
        <span style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
          <span style={{ width: 10, height: 10, borderRadius: "50%", background: "#00A6B2" }} />
          Waterbodies
        </span>
        <span style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
          <span style={{ width: 10, height: 10, borderRadius: "50%", background: "#36B37E" }} />
          Rainfall stations
        </span>
        <span style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
          <span style={{ width: 10, height: 10, borderRadius: "50%", background: "#F4B942" }} />
          Groundwater stations
        </span>
        <span style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
          <span style={{ width: 10, height: 10, borderRadius: "50%", background: "#DC5353" }} />
          Verified reports (approx.)
        </span>
        <span style={{ marginLeft: "auto", color: "var(--text-muted)" }}>
          CRS: EPSG:4326 · PostGIS Ready
        </span>
      </div>
    </div>
  );
}
