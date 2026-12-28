import React, { useEffect, useState } from "react";
import { LogOut, ShieldCheck, Upload } from "lucide-react";
import { api, clearAuth, saveAuth } from "../services/api.js";
import { StatusBadge } from "../components/DataTypeBadge.jsx";

export default function AdminPage({ user, onAuthChange, onDataChange }) {
  const [tab, setTab] = useState("queue");
  const [username, setUsername] = useState("admin");
  const [password, setPassword] = useState("");
  const [loginError, setLoginError] = useState("");

  const [reports, setReports] = useState([]);
  const [auditLogs, setAuditLogs] = useState([]);
  const [noteById, setNoteById] = useState({});
  const [msg, setMsg] = useState("");

  // Importer state
  const [datasetKind, setDatasetKind] = useState("rainfall");
  const [title, setTitle] = useState("");
  const [publisher, setPublisher] = useState("");
  const [url, setUrl] = useState("");
  const [licence, setLicence] = useState("Open Government Data");
  const [dataType, setDataType] = useState("sample");
  const [file, setFile] = useState(null);
  const [importResult, setImportResult] = useState(null);

  const loadAdminData = async () => {
    if (!user || user.role !== "admin") return;
    try {
      const [rep, logs] = await Promise.all([api.adminReports(), api.adminAuditLogs()]);
      setReports(rep);
      setAuditLogs(logs);
    } catch (err) {
      setMsg(err.message);
    }
  };

  useEffect(() => {
    loadAdminData();
  }, [user]);

  async function handleLogin(e) {
    e.preventDefault();
    setLoginError("");
    try {
      const res = await api.login(username.trim(), password);
      saveAuth(res.access_token, res.user);
      setPassword("");
      onAuthChange(res.user);
    } catch (err) {
      setLoginError(err.message);
    }
  }

  function handleLogout() {
    clearAuth();
    onAuthChange(null);
  }

  async function handleDecision(reportId, status) {
    const note = (noteById[reportId] || "").trim() || `Marked ${status} by administrator.`;
    try {
      await api.adminReviewReport(reportId, status, note);
      setMsg(`Report #${reportId} updated to ${status}.`);
      await loadAdminData();
      if (onDataChange) onDataChange();
    } catch (err) {
      setMsg(err.message);
    }
  }

  async function handleImport(e) {
    e.preventDefault();
    if (!file) return;
    setImportResult(null);
    const fd = new FormData();
    fd.append("dataset_kind", datasetKind);
    fd.append("title", title);
    fd.append("publisher", publisher);
    fd.append("url", url);
    fd.append("licence", licence);
    fd.append("data_type", dataType);
    fd.append("file", file);
    try {
      const res = await api.adminImport(fd);
      setImportResult(res);
      if (res.ok) {
        loadAdminData();
        if (onDataChange) onDataChange();
      }
    } catch (err) {
      setImportResult({ ok: false, message: err.message, errors: [] });
    }
  }

  if (!user) {
    return (
      <div style={{ maxWidth: 460, margin: "24px auto" }}>
        <div className="card">
          <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 8 }}>
            <ShieldCheck size={22} color="#063B5C" />
            <h1 style={{ margin: 0, fontSize: 20 }}>Administrator / Analyst Sign In</h1>
          </div>
          <p className="card-subtitle" style={{ marginBottom: 14 }}>
            Passwords are verified against salted bcrypt hashes on the server (NFR-05).
          </p>
          {loginError && <div className="banner banner-red">{loginError}</div>}
          <form onSubmit={handleLogin} style={{ display: "flex", flexDirection: "column", gap: 12 }}>
            <div className="form-field">
              <label htmlFor="login-user">Username</label>
              <input id="login-user" value={username} onChange={(e) => setUsername(e.target.value)} required />
            </div>
            <div className="form-field">
              <label htmlFor="login-pass">Password</label>
              <input id="login-pass" type="password" value={password} onChange={(e) => setPassword(e.target.value)} required />
            </div>
            <button type="submit" className="btn btn-primary">Sign In</button>
          </form>
          <div className="banner banner-amber" style={{ marginTop: 14, marginBottom: 0, fontSize: 12 }}>
            <span>
              <strong>Local Demo Accounts:</strong> <span className="mono">admin</span> or{" "}
              <span className="mono">analyst</span> (see <span className="mono">README.md</span>{" "}
              for dev environment variables).
            </span>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>Administration Console</h1>
          <p className="page-subtitle">
            Signed in as <strong>{user.full_name || user.username}</strong> ({user.role}). Every
            verification, import, and review action is logged with user and timestamp (FR-54).
          </p>
        </div>
        <button className="btn btn-secondary" onClick={handleLogout}>
          <LogOut size={14} /> Sign Out
        </button>
      </div>

      {user.role !== "admin" ? (
        <div className="banner banner-info">
          <span>
            You are signed in as an <strong>Analyst</strong>. Report verification and dataset
            imports require the <strong>Administrator</strong> role (FR-53). Use the Drought
            Indicators and Distribution Support pages for analyst workflows.
          </span>
        </div>
      ) : (
        <>
          <div className="tabs">
            <button className={`tab-btn ${tab === "queue" ? "active" : ""}`} onClick={() => setTab("queue")}>
              Review Queue ({reports.length})
            </button>
            <button className={`tab-btn ${tab === "import" ? "active" : ""}`} onClick={() => setTab("import")}>
              Import Dataset
            </button>
            <button className={`tab-btn ${tab === "audit" ? "active" : ""}`} onClick={() => setTab("audit")}>
              Audit Log ({auditLogs.length})
            </button>
          </div>

          {msg && <div className="banner banner-green">{msg}</div>}

          {tab === "queue" && (
            <div className="card">
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>ID</th>
                      <th>Locality &amp; Issue</th>
                      <th>Date</th>
                      <th>Status</th>
                      <th>Review Note</th>
                      <th>Actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    {reports.map((r) => (
                      <tr key={r.id}>
                        <td className="mono">#{r.id}</td>
                        <td>
                          <strong>{r.area_text}</strong> · {r.category}
                          <div style={{ fontSize: 12, color: "var(--text-secondary)", marginTop: 3 }}>
                            {r.description}
                          </div>
                          {r.latitude != null && (
                            <div className="mono" style={{ fontSize: 11, color: "var(--text-muted)" }}>
                              Exact (admin-only): {r.latitude}, {r.longitude}
                            </div>
                          )}
                        </td>
                        <td className="mono">{r.shortage_date}</td>
                        <td><StatusBadge status={r.status} /></td>
                        <td>
                          <input
                            type="text"
                            placeholder="Note..."
                            value={noteById[r.id] || ""}
                            onChange={(e) => setNoteById({ ...noteById, [r.id]: e.target.value })}
                            style={{ width: 150, padding: "5px 8px", border: "1px solid var(--border-strong)", borderRadius: 4, fontSize: 12 }}
                          />
                        </td>
                        <td>
                          <div style={{ display: "flex", gap: 4, flexWrap: "wrap" }}>
                            <button className="btn btn-sm btn-success" onClick={() => handleDecision(r.id, "verified")}>Verify</button>
                            <button className="btn btn-sm btn-danger" onClick={() => handleDecision(r.id, "rejected")}>Reject</button>
                            <button className="btn btn-sm btn-secondary" onClick={() => handleDecision(r.id, "resolved")}>Resolve</button>
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {tab === "import" && (
            <div className="card" style={{ maxWidth: 720 }}>
              <h2 className="card-title" style={{ marginBottom: 6 }}>Atomic Dataset Importer (CSV / GeoJSON)</h2>
              <p className="card-subtitle" style={{ marginBottom: 14 }}>
                If any row or feature fails validation, the entire import is rejected and existing
                database records remain unchanged (NFR-13).
              </p>

              {importResult && (
                <div className={`banner ${importResult.ok ? "banner-green" : "banner-red"}`}>
                  <div>
                    <strong>{importResult.message}</strong>
                    {importResult.errors?.length > 0 && (
                      <ul style={{ margin: "6px 0 0", paddingLeft: 18 }}>
                        {importResult.errors.map((err, i) => (
                          <li key={i}>Row {err.row}: {err.error}</li>
                        ))}
                      </ul>
                    )}
                  </div>
                </div>
              )}

              <form onSubmit={handleImport} className="form-grid">
                <div className="form-field">
                  <label>Dataset Kind</label>
                  <select value={datasetKind} onChange={(e) => setDatasetKind(e.target.value)}>
                    <option value="rainfall">Rainfall Observations (CSV)</option>
                    <option value="groundwater">Groundwater Observations (CSV)</option>
                    <option value="waterbodies">Waterbodies (GeoJSON)</option>
                  </select>
                </div>
                <div className="form-field">
                  <label>Data Type Label *</label>
                  <select value={dataType} onChange={(e) => setDataType(e.target.value)}>
                    <option value="sample">Sample Data</option>
                    <option value="simulated">Simulated Data</option>
                    <option value="actual">Actual Official Data</option>
                  </select>
                </div>
                <div className="form-field">
                  <label>Dataset Title *</label>
                  <input required value={title} onChange={(e) => setTitle(e.target.value)} placeholder="e.g., IMD Villupuram 2026 Rainfall" />
                </div>
                <div className="form-field">
                  <label>Publisher *</label>
                  <input required value={publisher} onChange={(e) => setPublisher(e.target.value)} placeholder="e.g., IMD / CGWB / TNGIS" />
                </div>
                <div className="form-field">
                  <label>Source URL</label>
                  <input value={url} onChange={(e) => setUrl(e.target.value)} placeholder="https://..." />
                </div>
                <div className="form-field">
                  <label>Licence / Terms *</label>
                  <input required value={licence} onChange={(e) => setLicence(e.target.value)} />
                </div>
                <div className="form-field full">
                  <label>File (CSV or GeoJSON, max 10 MB) *</label>
                  <input type="file" required accept=".csv,.geojson,.json" onChange={(e) => setFile(e.target.files?.[0] || null)} />
                </div>
                <div className="form-field full">
                  <button type="submit" className="btn btn-primary">
                    <Upload size={14} /> Validate &amp; Import
                  </button>
                </div>
              </form>
            </div>
          )}

          {tab === "audit" && (
            <div className="card">
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>Time</th>
                      <th>User</th>
                      <th>Action</th>
                      <th>Entity</th>
                      <th>Details</th>
                    </tr>
                  </thead>
                  <tbody>
                    {auditLogs.map((log) => (
                      <tr key={log.id}>
                        <td className="mono">{log.created_at.replace("T", " ").slice(0, 19)}</td>
                        <td>{log.user}</td>
                        <td><span className="badge badge-neutral">{log.action}</span></td>
                        <td className="mono">{log.entity} {log.entity_id || ""}</td>
                        <td style={{ fontSize: 12 }}>{log.details || "—"}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
}
