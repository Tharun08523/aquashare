"""Load clearly labelled sample/simulated dummy datasets through the real AquaShare API.

Usage (from project root, with backend running on port 8000):
    python3 scripts/load_sample_data.py
"""

import os
import sys
from pathlib import Path

import httpx

BASE_URL = os.getenv("AQUASHARE_API_URL", "http://127.0.0.1:8000/api/v1")
ADMIN_USER = os.getenv("AQUASHARE_DEMO_ADMIN_USER", "admin")
ADMIN_PASS = os.getenv("AQUASHARE_DEMO_ADMIN_PASSWORD", "AquaAdmin@2026")
SAMPLE_DIR = Path(__file__).resolve().parent.parent / "data" / "sample"

DATASETS = [
    {
        "file": "villupuram_sample_waterbodies_extra.geojson",
        "kind": "waterbodies",
        "title": "Villupuram Extended Sample Waterbodies (Demo Batch 2)",
        "publisher": "AquaShare Sample Generator",
        "url": "https://tngis.tn.gov.in/ (awaiting official import)",
        "licence": "Demonstration Sample Only — Not Official Data",
        "data_type": "sample",
        "notes": "Includes 1 blank-name feature imported as Unnamed (FR-10).",
    },
    {
        "file": "villupuram_sample_rainfall_extra.csv",
        "kind": "rainfall",
        "title": "Villupuram Extended Sample Rainfall Gauges (Demo Batch 2)",
        "publisher": "AquaShare Sample Generator",
        "url": "https://mausam.imd.gov.in/ (awaiting official import)",
        "licence": "Demonstration Sample Only — Not Official Data",
        "data_type": "sample",
        "notes": "Includes 1 intentional null gap on Mailam 2026-11-01 (FR-33).",
    },
    {
        "file": "villupuram_simulated_groundwater_extra.csv",
        "kind": "groundwater",
        "title": "Villupuram Extended Simulated Groundwater (Demo Batch 2)",
        "publisher": "AquaShare Sample Generator",
        "url": "https://cgwb.gov.in/ (awaiting official import)",
        "licence": "Demonstration Simulated Data Only — Not Official Data",
        "data_type": "simulated",
        "notes": "6-year post-monsoon series showing stable (Tindivanam) and recovering (Kandamangalam) BR-04 trends.",
    },
]


def main() -> int:
    with httpx.Client(timeout=20.0) as client:
        login_resp = client.post(
            f"{BASE_URL}/auth/login",
            json={"username": ADMIN_USER, "password": ADMIN_PASS},
        )
        if login_resp.status_code != 200:
            print(f"Login failed ({login_resp.status_code}): {login_resp.text}", file=sys.stderr)
            return 1
        token = login_resp.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        existing_titles = {s["title"] for s in client.get(f"{BASE_URL}/sources").json()}

        for ds in DATASETS:
            if ds["title"] in existing_titles:
                print(f"SKIP (already imported): {ds['title']}")
                continue
            path = SAMPLE_DIR / ds["file"]
            mime = "application/geo+json" if path.suffix == ".geojson" else "text/csv"
            with path.open("rb") as fh:
                resp = client.post(
                    f"{BASE_URL}/admin/imports",
                    headers=headers,
                    data={
                        "dataset_kind": ds["kind"],
                        "title": ds["title"],
                        "publisher": ds["publisher"],
                        "url": ds["url"],
                        "licence": ds["licence"],
                        "data_type": ds["data_type"],
                        "notes": ds["notes"],
                    },
                    files={"file": (path.name, fh, mime)},
                )
            body = resp.json()
            if not resp.is_success or not body.get("ok"):
                print(f"FAIL {ds['file']}: {body}", file=sys.stderr)
                return 1
            print(f"OK   {ds['file']} -> {body['imported_count']} record(s) ({ds['data_type']})")

        summary = client.get(f"{BASE_URL}/dashboard/summary").json()
        print("\nUpdated Dashboard Totals:")
        print(f"  Waterbodies : {summary['waterbodies']['total']} (actual: {summary['waterbodies']['actual_count']}, sample/sim: {summary['waterbodies']['sample_or_simulated_count']})")
        print(f"  Rainfall    : {summary['rainfall']['observation_count']} observations")
        print(f"  Groundwater : {summary['groundwater']['observation_count']} observations")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
