import React from "react";

export function DataTypeBadge({ type }) {
  const normalized = (type || "sample").toLowerCase();
  const labels = {
    actual: "Actual Data",
    sample: "Sample Data",
    simulated: "Simulated Data",
  };
  const label = labels[normalized] || normalized;
  return (
    <span className={`badge badge-${normalized}`}>
      <span
        style={{
          width: 6,
          height: 6,
          borderRadius: "50%",
          background: "currentColor",
          display: "inline-block",
        }}
      />
      {label}
    </span>
  );
}

export function StatusBadge({ status }) {
  const normalized = (status || "pending").toLowerCase();
  const labelMap = {
    pending: "Pending",
    verified: "Verified",
    rejected: "Rejected",
    duplicate: "Duplicate",
    resolved: "Resolved",
    clear: "Clear",
    cloud_affected: "Cloud Affected",
    pending_review: "Human Review Required",
    accepted: "Accepted",
    modified: "Modified",
    normal: "Normal",
    watch: "Watch",
    critical: "Critical",
  };
  const clsMap = {
    pending: "badge-pending",
    verified: "badge-verified",
    rejected: "badge-rejected",
    duplicate: "badge-neutral",
    resolved: "badge-info",
    clear: "badge-clear",
    cloud_affected: "badge-cloud_affected",
    pending_review: "badge-simulated",
    accepted: "badge-accepted",
    modified: "badge-warning",
    normal: "badge-normal",
    watch: "badge-warning",
    critical: "badge-critical",
  };
  return (
    <span className={`badge ${clsMap[normalized] || "badge-neutral"}`}>
      {labelMap[normalized] || status}
    </span>
  );
}
