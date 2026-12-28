import React, { useEffect, useState } from "react";
import { Plus, Scale, Trash2 } from "lucide-react";
import { api } from "../services/api.js";
import { StatusBadge } from "../components/DataTypeBadge.jsx";

export default function AllocationPage({ user, onNavigate }) {
  const [title, setTitle] = useState("Dry-Season Fair Allocation (Demo)");
  const [supply, setSupply] = useState("110000");
  const [losses, setLosses] = useState("10000");
  const [lpcd, setLpcd] = useState("55");
  const [days, setDays] = useState("1");
  const [areas, setAreas] = useState([
    { name: "Block A (Sample)", population: "1000", other_demand_litres: "10000" },
    { name: "Block B (Sample)", population: "3000", other_demand_litres: "25000" },
  ]);
  const [latest, setLatest] = useState(null);
  const [history, setHistory] = useState([]);
  const [reviewNote, setReviewNote] = useState("");
  const [error, setError] = useState("");

  const loadHistory = () => api.allocations().then(setHistory).catch(() => {});

  useEffect(() => {
    loadHistory();
  }, []);

  function updateArea(idx, field, value) {
    setAreas((prev) => prev.map((a, i) => (i === idx ? { ...a, [field]: value } : a)));
  }

  async function handleGenerate(e) {
    e.preventDefault();
    setError("");
    try {
      const res = await api.createAllocation({
        title,
        available_supply_litres: Number(supply),
        losses_litres: Number(losses),
        lpcd: Number(lpcd),
        days: Number(days),
        areas: areas.map((a) => ({
          name: a.name,
          population: Number(a.population),
          other_demand_litres: Number(a.other_demand_litres || 0),
        })),
      });
      setLatest(res);
      loadHistory();
    } catch (err) {
      setError(err.message);
    }
  }

  async function handleReview(id, decision) {
    setError("");
    try {
      await api.reviewAllocation(id, decision, reviewNote.trim() || `Marked ${decision} after human review.`);
      setReviewNote("");
      loadHistory();
      if (latest && latest.id === id) {
        setLatest({ ...latest, status: decision });
      }
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>Fair-Distribution Decision Support</h1>
          <p className="page-subtitle">
            Transparent proportional sharing prioritizing minimum drinking-water needs (55 LPCD
            Jal Jeevan Mission starting value). Advisory only — never controls real water releases.
          </p>
        </div>
        <StatusBadge status="pending_review" />
      </div>

      {!user && (
        <div className="banner banner-info">
          <span>Sign in as an <strong>Analyst</strong> or <strong>Administrator</strong> to generate scenarios and record human review decisions.</span>
          <button className="btn btn-sm btn-primary" onClick={() => onNavigate("admin")}>
            Go to Login
          </button>
        </div>
      )}

      {error && <div className="banner banner-red">{error}</div>}

      <div className="card" style={{ marginBottom: 20 }}>
        <h2 className="card-title" style={{ marginBottom: 12 }}>Create Allocation Scenario</h2>
        <form onSubmit={handleGenerate}>
          <div className="form-grid" style={{ marginBottom: 16 }}>
            <div className="form-field full">
              <label>Scenario Title</label>
              <input value={title} onChange={(e) => setTitle(e.target.value)} required />
            </div>
            <div className="form-field">
              <label>Available Supply (litres)</label>
              <input type="number" min="0" step="any" value={supply} onChange={(e) => setSupply(e.target.value)} required />
            </div>
            <div className="form-field">
              <label>Stated Losses (litres)</label>
              <input type="number" min="0" step="any" value={losses} onChange={(e) => setLosses(e.target.value)} required />
            </div>
            <div className="form-field">
              <label>Drinking-Water Norm (LPCD)</label>
              <input type="number" min="1" max="500" step="any" value={lpcd} onChange={(e) => setLpcd(e.target.value)} required />
            </div>
            <div className="form-field">
              <label>Number of Days</label>
              <input type="number" min="1" max="365" value={days} onChange={(e) => setDays(e.target.value)} required />
            </div>
          </div>

          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8 }}>
            <strong style={{ fontSize: 13 }}>Areas &amp; Demands</strong>
            <button
              type="button"
              className="btn btn-sm btn-secondary"
              onClick={() => setAreas([...areas, { name: `Block ${areas.length + 1}`, population: "1000", other_demand_litres: "0" }])}
            >
              <Plus size={13} /> Add Area
            </button>
          </div>

          <div className="table-wrap" style={{ marginBottom: 14 }}>
            <table>
              <thead>
                <tr>
                  <th>Area Name</th>
                  <th>Population</th>
                  <th>Other Demand (L)</th>
                  <th />
                </tr>
              </thead>
              <tbody>
                {areas.map((a, idx) => (
                  <tr key={idx}>
                    <td>
                      <input value={a.name} onChange={(e) => updateArea(idx, "name", e.target.value)} required style={{ width: "100%", padding: 6, border: "1px solid var(--border-strong)", borderRadius: 4 }} />
                    </td>
                    <td>
                      <input type="number" min="0" value={a.population} onChange={(e) => updateArea(idx, "population", e.target.value)} required style={{ width: "100%", padding: 6, border: "1px solid var(--border-strong)", borderRadius: 4 }} />
                    </td>
                    <td>
                      <input type="number" min="0" step="any" value={a.other_demand_litres} onChange={(e) => updateArea(idx, "other_demand_litres", e.target.value)} style={{ width: "100%", padding: 6, border: "1px solid var(--border-strong)", borderRadius: 4 }} />
                    </td>
                    <td>
                      {areas.length > 1 && (
                        <button type="button" className="btn btn-sm btn-danger" onClick={() => setAreas(areas.filter((_, i) => i !== idx))}>
                          <Trash2 size={13} />
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <button type="submit" className="btn btn-primary" disabled={!user}>
            <Scale size={15} /> Generate Advisory Proposal
          </button>
        </form>
      </div>

      {latest && (
        <div className="card" style={{ marginBottom: 20 }}>
          <div className="card-header">
            <div>
              <h2 className="card-title">{latest.title} — Calculation Breakdown</h2>
              <p className="card-subtitle">
                Net distributable: <strong className="tabular">{latest.result.net_distributable_litres.toLocaleString()} L</strong> ·
                Allocated: <strong className="tabular">{latest.result.total_allocated_litres.toLocaleString()} L</strong> ·
                Unmet demand: <strong className="tabular">{latest.result.total_unmet_demand_litres.toLocaleString()} L</strong>
              </p>
            </div>
            <StatusBadge status={latest.status} />
          </div>

          <div className="table-wrap" style={{ marginBottom: 14 }}>
            <table>
              <thead>
                <tr>
                  <th>Area</th>
                  <th>Pop.</th>
                  <th>Min Need (L)</th>
                  <th>Recommended (L)</th>
                  <th>Unmet (L)</th>
                  <th>Reason</th>
                </tr>
              </thead>
              <tbody>
                {latest.result.allocations.map((row) => (
                  <tr key={row.name}>
                    <td><strong>{row.name}</strong></td>
                    <td className="tabular">{row.population.toLocaleString()}</td>
                    <td className="tabular">{row.min_drinking_need_litres.toLocaleString()}</td>
                    <td className="tabular"><strong>{row.recommended_allocation_litres.toLocaleString()}</strong></td>
                    <td className="tabular">{row.unmet_demand_litres.toLocaleString()}</td>
                    <td style={{ fontSize: 12 }}>{row.reason}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div style={{ fontSize: 12.5, background: "var(--surface-low)", padding: 12, borderRadius: 6, marginBottom: 12 }}>
            <strong>Steps &amp; Assumptions:</strong>
            <ul style={{ margin: "6px 0 0", paddingLeft: 18 }}>
              {latest.result.steps.map((s, i) => <li key={i}>{s}</li>)}
            </ul>
          </div>

          <div className="banner banner-amber" style={{ marginBottom: 12 }}>
            <span>{latest.result.limitations}</span>
          </div>

          {user && latest.status === "pending_review" && (
            <div style={{ display: "flex", gap: 8, flexWrap: "wrap", alignItems: "center" }}>
              <input
                type="text"
                value={reviewNote}
                onChange={(e) => setReviewNote(e.target.value)}
                placeholder="Reason for human decision (required)..."
                style={{ flex: 1, minWidth: 220, padding: "8px 10px", border: "1px solid var(--border-strong)", borderRadius: 6 }}
              />
              <button className="btn btn-success" onClick={() => handleReview(latest.id, "accepted")}>Accept</button>
              <button className="btn btn-secondary" onClick={() => handleReview(latest.id, "modified")}>Mark Modified</button>
              <button className="btn btn-danger" onClick={() => handleReview(latest.id, "rejected")}>Reject</button>
            </div>
          )}
        </div>
      )}

      {history.length > 0 && (
        <div className="card">
          <h2 className="card-title" style={{ marginBottom: 10 }}>Saved Scenarios</h2>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Title</th>
                  <th>Supply (L)</th>
                  <th>Losses (L)</th>
                  <th>Status</th>
                  <th>Review Note</th>
                </tr>
              </thead>
              <tbody>
                {history.map((s) => (
                  <tr key={s.id}>
                    <td><strong>{s.title}</strong></td>
                    <td className="tabular">{s.supply.toLocaleString()}</td>
                    <td className="tabular">{s.losses.toLocaleString()}</td>
                    <td><StatusBadge status={s.status} /></td>
                    <td>{s.review_note || "—"}</td>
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
