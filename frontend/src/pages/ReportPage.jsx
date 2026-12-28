import React, { useState } from "react";
import { CheckCircle2, Search } from "lucide-react";
import { api } from "../services/api.js";
import { StatusBadge } from "../components/DataTypeBadge.jsx";

export default function ReportPage({ mode = "submit", onSubmitted }) {
  const [tab, setTab] = useState(mode);
  const today = new Date().toISOString().slice(0, 10);

  // Submit form state
  const [areaText, setAreaText] = useState("");
  const [category, setCategory] = useState("Water scarcity");
  const [shortageDate, setShortageDate] = useState(today);
  const [description, setDescription] = useState("");
  const [lat, setLat] = useState("");
  const [lon, setLon] = useState("");
  const [contactInfo, setContactInfo] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [created, setCreated] = useState(null);

  // Track form state
  const [trackCode, setTrackCode] = useState("");
  const [trackResult, setTrackResult] = useState(null);
  const [trackError, setTrackError] = useState("");

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");
    setCreated(null);
    setSubmitting(true);
    try {
      const payload = {
        area_text: areaText.trim(),
        category,
        description: description.trim(),
        shortage_date: shortageDate,
        latitude: lat.trim() ? Number(lat) : null,
        longitude: lon.trim() ? Number(lon) : null,
        contact_info: contactInfo.trim() || null,
      };
      const res = await api.submitReport(payload);
      setCreated(res);
      setAreaText("");
      setDescription("");
      setLat("");
      setLon("");
      setContactInfo("");
      if (onSubmitted) onSubmitted();
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  }

  async function handleTrack(e) {
    e.preventDefault();
    setTrackError("");
    setTrackResult(null);
    try {
      const res = await api.trackReport(trackCode.trim());
      setTrackResult(res);
    } catch (err) {
      setTrackError(err.message);
    }
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>Community Shortage Reporting</h1>
          <p className="page-subtitle">
            Submit a local water shortage report without creating an account. Every new report stays{" "}
            <strong>Pending</strong> until an administrator verifies it (BR-02). Exact coordinates
            and contact info remain admin-only (BR-07).
          </p>
        </div>
      </div>

      <div className="tabs">
        <button
          className={`tab-btn ${tab === "submit" ? "active" : ""}`}
          onClick={() => setTab("submit")}
        >
          Submit Shortage Report
        </button>
        <button
          className={`tab-btn ${tab === "track" ? "active" : ""}`}
          onClick={() => setTab("track")}
        >
          Track Report Status
        </button>
      </div>

      {tab === "submit" ? (
        <div className="card" style={{ maxWidth: 760 }}>
          {created && (
            <div className="banner banner-green">
              <div className="banner-left">
                <CheckCircle2 size={18} />
                <div>
                  <strong>Report submitted as Pending.</strong> Save your tracking code:{" "}
                  <span
                    className="mono"
                    style={{
                      background: "#fff",
                      padding: "2px 8px",
                      borderRadius: 4,
                      border: "1px solid #b3e5cf",
                      fontWeight: 700,
                    }}
                  >
                    {created.tracking_code}
                  </span>
                </div>
              </div>
              <button
                className="btn btn-sm btn-secondary"
                onClick={() => {
                  setTrackCode(created.tracking_code);
                  setTab("track");
                }}
              >
                Track Now
              </button>
            </div>
          )}

          {error && <div className="banner banner-red">{error}</div>}

          <form onSubmit={handleSubmit} className="form-grid">
            <div className="form-field">
              <label htmlFor="rep-area">Area / Village / Ward *</label>
              <input
                id="rep-area"
                type="text"
                required
                minLength={2}
                maxLength={120}
                value={areaText}
                onChange={(e) => setAreaText(e.target.value)}
                placeholder="e.g., Sample Ward, Tindivanam"
              />
            </div>

            <div className="form-field">
              <label htmlFor="rep-category">Category *</label>
              <select
                id="rep-category"
                value={category}
                onChange={(e) => setCategory(e.target.value)}
              >
                <option>Water scarcity</option>
                <option>Empty public water tank</option>
                <option>Damaged pipeline</option>
                <option>Water contamination concern</option>
                <option>Low groundwater / borewell dry</option>
              </select>
            </div>

            <div className="form-field">
              <label htmlFor="rep-date">Date Observed *</label>
              <input
                id="rep-date"
                type="date"
                required
                max={today}
                value={shortageDate}
                onChange={(e) => setShortageDate(e.target.value)}
              />
              <span className="form-hint">Future dates are rejected by the server.</span>
            </div>

            <div className="form-field">
              <label htmlFor="rep-contact">Contact (Optional · Admin Only)</label>
              <input
                id="rep-contact"
                type="text"
                maxLength={160}
                value={contactInfo}
                onChange={(e) => setContactInfo(e.target.value)}
                placeholder="Optional phone or email (never shown publicly)"
              />
            </div>

            <div className="form-field full">
              <label htmlFor="rep-desc">Description *</label>
              <textarea
                id="rep-desc"
                rows={4}
                required
                minLength={10}
                maxLength={1000}
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                placeholder="Describe the water issue briefly (10–1000 characters)..."
              />
            </div>

            <div className="form-field">
              <label htmlFor="rep-lat">Latitude (Optional)</label>
              <input
                id="rep-lat"
                type="number"
                step="any"
                min={-90}
                max={90}
                value={lat}
                onChange={(e) => setLat(e.target.value)}
                placeholder="e.g., 11.9401"
              />
            </div>

            <div className="form-field">
              <label htmlFor="rep-lon">Longitude (Optional)</label>
              <input
                id="rep-lon"
                type="number"
                step="any"
                min={-180}
                max={180}
                value={lon}
                onChange={(e) => setLon(e.target.value)}
                placeholder="e.g., 79.4861"
              />
              <span className="form-hint">Provide both latitude and longitude, or leave both blank.</span>
            </div>

            <div className="form-field full" style={{ marginTop: 6 }}>
              <button type="submit" className="btn btn-primary" disabled={submitting}>
                {submitting ? "Submitting..." : "Submit Report for Verification"}
              </button>
            </div>
          </form>
        </div>
      ) : (
        <div className="card" style={{ maxWidth: 560 }}>
          <h2 className="card-title" style={{ marginBottom: 6 }}>Track a Submitted Report</h2>
          <p className="card-subtitle" style={{ marginBottom: 14 }}>
            Enter the tracking code you received after submission (e.g. <span className="mono">AQS-XXXX-XXXX</span>).
          </p>
          <form onSubmit={handleTrack} style={{ display: "flex", gap: 8, marginBottom: 14 }}>
            <input
              type="text"
              required
              value={trackCode}
              onChange={(e) => setTrackCode(e.target.value)}
              placeholder="AQS-XXXX-XXXX"
              aria-label="Tracking code"
              className="mono"
              style={{
                flex: 1,
                padding: "8px 12px",
                border: "1px solid var(--border-strong)",
                borderRadius: 6,
              }}
            />
            <button type="submit" className="btn btn-primary">
              <Search size={14} /> Check Status
            </button>
          </form>

          {trackError && <div className="banner banner-red">{trackError}</div>}

          {trackResult && (
            <div className="card" style={{ background: "var(--surface-low)" }}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8 }}>
                <strong>{trackResult.area_text}</strong>
                <StatusBadge status={trackResult.status} />
              </div>
              <div style={{ fontSize: 13, color: "var(--text-secondary)", display: "grid", gap: 4 }}>
                <div>Category: {trackResult.category}</div>
                <div>Date observed: <span className="mono">{trackResult.shortage_date}</span></div>
                {trackResult.latest_note && (
                  <div style={{ marginTop: 6 }}>
                    <strong>Reviewer note:</strong> {trackResult.latest_note}
                  </div>
                )}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
