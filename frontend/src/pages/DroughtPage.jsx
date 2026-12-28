import React, { useState } from "react";
import { Info } from "lucide-react";
import { api } from "../services/api.js";

function IndicatorCard({ indicator, title }) {
  if (!indicator) return null;
  const isInsufficient = indicator.status === "insufficient_data";
  return (
    <div className="card" style={{ display: "flex", flexDirection: "column", gap: 10 }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8 }}>
        <h2 className="card-title">{title}</h2>
        <span className={`badge ${isInsufficient ? "badge-warning" : "badge-info"}`}>
          {indicator.category}
        </span>
      </div>
      <div className="kpi-value-row tabular">
        <span className="kpi-value">{indicator.value != null ? indicator.value : "—"}</span>
        <span className="kpi-unit">{indicator.unit}</span>
      </div>
      <div style={{ fontSize: 12, background: "var(--surface-low)", padding: 10, borderRadius: 6 }}>
        <strong>Formula:</strong> {indicator.formula}
      </div>
      <div style={{ fontSize: 12, color: "var(--text-secondary)" }}>
        <strong>Uncertainty / notes:</strong> {indicator.uncertainty}
      </div>
      <div style={{ fontSize: 11.5, color: "var(--amber-dark)", background: "var(--amber-tint)", padding: 8, borderRadius: 6 }}>
        {indicator.disclaimer}
      </div>
    </div>
  );
}

export default function DroughtPage({ user, onNavigate }) {
  const [form, setForm] = useState({
    area_label: "Villupuram District (Sample)",
    period_start: "2026-10-01",
    period_end: "2026-12-20",
    actual_rainfall_mm: "80",
    normal_rainfall_mm: "100",
    ndvi_current: "",
    ndvi_baseline: "",
    water_area_current_ha: "24.8",
    water_area_baseline_ha: "39.4",
    groundwater_depth_current_mbgl: "8.1",
    groundwater_depth_baseline_mbgl: "6.5",
  });
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const numOrNull = (v) => (v === "" || v == null ? null : Number(v));

  async function handleCalculate(e) {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const payload = {
        area_label: form.area_label,
        period_start: form.period_start,
        period_end: form.period_end,
        actual_rainfall_mm: numOrNull(form.actual_rainfall_mm),
        normal_rainfall_mm: numOrNull(form.normal_rainfall_mm),
        ndvi_current: numOrNull(form.ndvi_current),
        ndvi_baseline: numOrNull(form.ndvi_baseline),
        water_area_current_ha: numOrNull(form.water_area_current_ha),
        water_area_baseline_ha: numOrNull(form.water_area_baseline_ha),
        groundwater_depth_current_mbgl: numOrNull(form.groundwater_depth_current_mbgl),
        groundwater_depth_baseline_mbgl: numOrNull(form.groundwater_depth_baseline_mbgl),
      };
      const res = await api.calculateDrought(payload);
      setResult(res);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>Drought-Risk Indicators</h1>
          <p className="page-subtitle">
            Meteorological, agricultural, and hydrological indicators are evaluated separately.
            Missing inputs return <strong>Insufficient data</strong> honestly (FR-42 to FR-45).
          </p>
        </div>
      </div>

      <div className="banner banner-amber">
        <div className="banner-left">
          <Info size={16} />
          <span>
            Indicators are <strong>not forecasts or official drought declarations</strong>. A
            rainfall deficit alone does not prove a drought.
          </span>
        </div>
      </div>

      {!user && (
        <div className="banner banner-info">
          <span>Sign in as an <strong>Analyst</strong> or <strong>Administrator</strong> to run and save drought indicator calculations.</span>
          <button className="btn btn-sm btn-primary" onClick={() => onNavigate("admin")}>
            Go to Login
          </button>
        </div>
      )}

      {error && <div className="banner banner-red">{error}</div>}

      <div className="card" style={{ marginBottom: 20 }}>
        <h2 className="card-title" style={{ marginBottom: 12 }}>Indicator Inputs (Test Values Editable)</h2>
        <form onSubmit={handleCalculate} className="form-grid">
          <div className="form-field">
            <label>Area Label</label>
            <input
              value={form.area_label}
              onChange={(e) => setForm({ ...form, area_label: e.target.value })}
              required
            />
          </div>
          <div className="form-field" style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8 }}>
            <div>
              <label>Period Start</label>
              <input type="date" value={form.period_start} onChange={(e) => setForm({ ...form, period_start: e.target.value })} required />
            </div>
            <div>
              <label>Period End</label>
              <input type="date" value={form.period_end} onChange={(e) => setForm({ ...form, period_end: e.target.value })} required />
            </div>
          </div>

          <div className="form-field">
            <label>Actual Rainfall (mm)</label>
            <input type="number" step="any" min="0" value={form.actual_rainfall_mm} onChange={(e) => setForm({ ...form, actual_rainfall_mm: e.target.value })} />
          </div>
          <div className="form-field">
            <label>Normal Rainfall (mm)</label>
            <input type="number" step="any" min="0.01" value={form.normal_rainfall_mm} onChange={(e) => setForm({ ...form, normal_rainfall_mm: e.target.value })} placeholder="Leave blank -> Insufficient data" />
          </div>

          <div className="form-field">
            <label>Current NDVI (optional)</label>
            <input type="number" step="0.01" min="-1" max="1" value={form.ndvi_current} onChange={(e) => setForm({ ...form, ndvi_current: e.target.value })} placeholder="Optional" />
          </div>
          <div className="form-field">
            <label>Baseline NDVI (optional)</label>
            <input type="number" step="0.01" min="-1" max="1" value={form.ndvi_baseline} onChange={(e) => setForm({ ...form, ndvi_baseline: e.target.value })} placeholder="Optional" />
          </div>

          <div className="form-field">
            <label>Surface Water Area — Current (ha)</label>
            <input type="number" step="any" min="0" value={form.water_area_current_ha} onChange={(e) => setForm({ ...form, water_area_current_ha: e.target.value })} />
          </div>
          <div className="form-field">
            <label>Surface Water Area — Baseline (ha)</label>
            <input type="number" step="any" min="0.01" value={form.water_area_baseline_ha} onChange={(e) => setForm({ ...form, water_area_baseline_ha: e.target.value })} />
          </div>

          <div className="form-field">
            <label>Groundwater Depth — Current (mbgl)</label>
            <input type="number" step="any" min="0" value={form.groundwater_depth_current_mbgl} onChange={(e) => setForm({ ...form, groundwater_depth_current_mbgl: e.target.value })} />
          </div>
          <div className="form-field">
            <label>Groundwater Depth — Baseline (mbgl)</label>
            <input type="number" step="any" min="0" value={form.groundwater_depth_baseline_mbgl} onChange={(e) => setForm({ ...form, groundwater_depth_baseline_mbgl: e.target.value })} />
          </div>

          <div className="form-field full">
            <button className="btn btn-primary" type="submit" disabled={!user || loading}>
              {loading ? "Calculating..." : "Calculate Separate Indicators"}
            </button>
          </div>
        </form>
      </div>

      {result && (
        <div className="grid-3">
          <IndicatorCard title="1. Meteorological" indicator={result.indicators.meteorological} />
          <IndicatorCard title="2. Agricultural" indicator={result.indicators.agricultural} />
          <IndicatorCard title="3. Hydrological" indicator={result.indicators.hydrological} />
        </div>
      )}
    </div>
  );
}
