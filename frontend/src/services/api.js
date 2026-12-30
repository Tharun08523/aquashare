const API_BASE = (import.meta.env.VITE_API_BASE || "/api/v1").replace(/\/+$/, "");

function getToken() {
  return sessionStorage.getItem("aquashare_token") || "";
}

export function saveAuth(token, user) {
  sessionStorage.setItem("aquashare_token", token);
  sessionStorage.setItem("aquashare_user", JSON.stringify(user));
}

export function clearAuth() {
  sessionStorage.removeItem("aquashare_token");
  sessionStorage.removeItem("aquashare_user");
}

export function loadSavedUser() {
  try {
    const raw = sessionStorage.getItem("aquashare_user");
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

async function request(path, options = {}) {
  const headers = { ...(options.headers || {}) };
  const token = getToken();
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }
  if (!(options.body instanceof FormData) && options.body && !headers["Content-Type"]) {
    headers["Content-Type"] = "application/json";
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  const contentType = (res.headers.get("content-type") || "").toLowerCase();
  const isJson = contentType.includes("application/json");

  if (!isJson) {
    const text = await res.text();
    const looksLikeHtml = text.trimStart().toLowerCase().startsWith("<!doctype") || text.trimStart().toLowerCase().startsWith("<html");
    if (looksLikeHtml) {
      throw new Error(
        `Received HTML instead of JSON from ${API_BASE}${path}. Make sure VITE_API_BASE points to your deployed FastAPI backend URL ending in /api/v1.`
      );
    }
    if (!res.ok) {
      throw new Error(text || `Request failed (${res.status})`);
    }
    throw new Error(`Unexpected non-JSON response (${contentType || "unknown"}) from ${path}`);
  }

  const data = await res.json();

  if (!res.ok) {
    const message =
      (data && typeof data === "object" && (data.detail || data.message)) ||
      `Request failed (${res.status})`;
    const err = new Error(typeof message === "string" ? message : JSON.stringify(message));
    err.status = res.status;
    err.data = data;
    throw err;
  }
  return data;
}

function withRegion(path, region) {
  if (!region || region === "all") return path;
  const sep = path.includes("?") ? "&" : "?";
  return `${path}${sep}region=${encodeURIComponent(region)}`;
}

export const api = {
  health: () => request("/health"),
  regions: () => request("/regions"),
  login: (username, password) =>
    request("/auth/login", { method: "POST", body: JSON.stringify({ username, password }) }),
  dashboardSummary: (region) => request(withRegion("/dashboard/summary", region)),
  areas: (level, region) =>
    request(withRegion(`/areas${level ? `?level=${encodeURIComponent(level)}` : ""}`, region)),
  waterbodies: ({ type, search, region, format = "json" } = {}) => {
    const params = new URLSearchParams();
    if (type) params.set("type", type);
    if (search) params.set("search", search);
    if (region && region !== "all") params.set("region", region);
    if (format) params.set("format", format);
    return request(`/waterbodies?${params.toString()}`);
  },
  waterbodyExtent: (id) => request(`/waterbodies/${id}/extent`),
  stations: (stationType, region) =>
    request(
      withRegion(
        `/stations${stationType ? `?station_type=${encodeURIComponent(stationType)}` : ""}`,
        region
      )
    ),
  rainfall: (stationId, region) =>
    request(
      withRegion(
        `/rainfall${stationId ? `?station_id=${encodeURIComponent(stationId)}` : ""}`,
        region
      )
    ),
  groundwater: (stationId) =>
    request(`/groundwater${stationId ? `?station_id=${encodeURIComponent(stationId)}` : ""}`),
  submitReport: (payload) =>
    request("/reports", { method: "POST", body: JSON.stringify(payload) }),
  trackReport: (trackingCode) =>
    request("/reports/track", { method: "POST", body: JSON.stringify({ tracking_code: trackingCode }) }),
  publicReports: (region) => request(withRegion("/reports", region)),
  adminReports: (status) =>
    request(`/admin/reports${status ? `?status=${encodeURIComponent(status)}` : ""}`),
  adminReviewReport: (id, status, note) =>
    request(`/admin/reports/${id}`, { method: "PATCH", body: JSON.stringify({ status, note }) }),
  adminImport: (formData) =>
    request("/admin/imports", { method: "POST", body: formData }),
  adminAuditLogs: () => request("/admin/audit-logs"),
  sources: () => request("/sources"),
  calculateDrought: (payload) =>
    request("/drought/calculate", { method: "POST", body: JSON.stringify(payload) }),
  droughtResults: () => request("/drought/results"),
  allocations: () => request("/allocations"),
  createAllocation: (payload) =>
    request("/allocations", { method: "POST", body: JSON.stringify(payload) }),
  reviewAllocation: (id, decision, review_note) =>
    request(`/allocations/${id}/review`, {
      method: "PATCH",
      body: JSON.stringify({ decision, review_note }),
    }),
};
