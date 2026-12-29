"""Seed real OpenStreetMap GIS boundaries/waterbodies (ODbL 1.0) plus clearly labelled
sample/simulated monitoring data for BOTH Villupuram District and Puducherry District.

HONESTY RULES (BR-01, BR-05):
- Boundaries and named waterbody polygons loaded from data/processed/*_osm.geojson are
  genuine OpenStreetMap data labelled 'actual' with ODbL 1.0 attribution and download date.
- Rainfall, groundwater, satellite, and shortage report demo records are explicitly labelled
  'sample' or 'simulated', NEVER 'actual'.
"""

import json
import os
from datetime import date
from pathlib import Path
from typing import Optional

from sqlalchemy.orm import Session

from app.core.security import generate_tracking_code, hash_password, hash_tracking_code
from app.models.entities import (
    Area,
    DataSource,
    GroundwaterObservation,
    RainfallObservation,
    SatelliteObservation,
    ShortageReport,
    Station,
    User,
    Waterbody,
)

PROC_DIR = Path(__file__).resolve().parents[3] / "data" / "processed"


def seed_users(db: Session) -> None:
    """Create demo admin and analyst accounts if no users exist yet."""
    if db.query(User).count() > 0:
        return
    admin_pw = os.getenv("AQUASHARE_DEMO_ADMIN_PASSWORD", "AquaAdmin@2026")
    analyst_pw = os.getenv("AQUASHARE_DEMO_ANALYST_PASSWORD", "AquaAnalyst@2026")
    db.add_all(
        [
            User(
                username="admin",
                full_name="District Officer (Demo)",
                password_hash=hash_password(admin_pw),
                role="admin",
                active=True,
            ),
            User(
                username="analyst",
                full_name="Water Analyst (Demo)",
                password_hash=hash_password(analyst_pw),
                role="analyst",
                active=True,
            ),
        ]
    )
    db.commit()


def _load_json(path: Path) -> Optional[dict]:
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def seed_sample_datasets(db: Session) -> None:
    """Populate real OSM GIS layers + labelled sample/simulated monitoring data for both regions."""
    if db.query(DataSource).count() > 0:
        return

    today = date.today()

    # 1. Real OpenStreetMap GIS Sources (ACTUAL data, ODbL 1.0)
    src_osm_vpm = DataSource(
        title="Villupuram District Boundary & Waterbodies (OpenStreetMap)",
        publisher="OpenStreetMap contributors via Nominatim & Overpass API",
        url="https://www.openstreetmap.org/relation/1819599",
        licence="ODbL 1.0 (https://opendatacommons.org/licenses/odbl/)",
        observed_from=today,
        observed_to=today,
        downloaded_on=today,
        data_type="actual",
        spatial_coverage="Villupuram District, Tamil Nadu",
        crs="EPSG:4326",
        processing_steps="Downloaded real admin boundary and named natural=water polygons; simplified boundary vertices for fast map display; area estimated in hectares from WGS 84 geometry.",
        notes="Actual geographic features © OpenStreetMap contributors. Confirm official boundaries against TNGIS before formal reporting.",
    )
    src_osm_py = DataSource(
        title="Puducherry District Boundary & Waterbodies (OpenStreetMap)",
        publisher="OpenStreetMap contributors via Nominatim & Overpass API",
        url="https://www.openstreetmap.org/relation/5335580",
        licence="ODbL 1.0 (https://opendatacommons.org/licenses/odbl/)",
        observed_from=today,
        observed_to=today,
        downloaded_on=today,
        data_type="actual",
        spatial_coverage="Puducherry District (Local Enclave)",
        crs="EPSG:4326",
        processing_steps="Filtered MultiPolygon to local Puducherry enclave (excludes Karaikal, Mahe, Yanam); downloaded named natural=water polygons from Overpass API.",
        notes="Actual geographic features © OpenStreetMap contributors.",
    )

    # 2. Labelled Sample / Simulated Monitoring Sources
    src_rain = DataSource(
        title="Villupuram & Puducherry Sample Rainfall Series (Demo)",
        publisher="AquaShare Sample Generator",
        url="https://mausam.imd.gov.in/ (awaiting official import)",
        licence="Demonstration Sample Only — Not Official Data",
        observed_from=date(2026, 7, 1),
        observed_to=date(2026, 12, 1),
        downloaded_on=today,
        data_type="sample",
        spatial_coverage="Villupuram & Puducherry (Sample)",
        crs="EPSG:4326",
        processing_steps="Includes intentional null gaps (FR-33) to prove missing values are never silently filled with zero.",
        notes="Replace with official IMD / India-WRIS CSV via Admin Imports.",
    )
    src_gw = DataSource(
        title="Villupuram & Puducherry Simulated Groundwater Levels (Demo)",
        publisher="AquaShare Sample Generator",
        url="https://cgwb.gov.in/ (awaiting official import)",
        licence="Demonstration Simulated Data Only — Not Official Data",
        observed_from=date(2021, 11, 15),
        observed_to=date(2026, 11, 15),
        downloaded_on=today,
        data_type="simulated",
        spatial_coverage="Villupuram & Puducherry (Simulated)",
        crs="EPSG:4326",
        processing_steps="Multi-year post-monsoon series to demonstrate BR-04 5-year trend evaluation.",
        notes="Measured in metres below ground level (mbgl): larger number = lower water table.",
    )
    src_sat = DataSource(
        title="Sentinel-2 Surface Water Spread (Simulated Demo)",
        publisher="AquaShare Sample Generator",
        url="https://dataspace.copernicus.eu/ (awaiting official processing)",
        licence="Demonstration Simulated Data Only — Not Official Data",
        observed_from=date(2025, 11, 10),
        observed_to=date(2026, 11, 12),
        downloaded_on=today,
        data_type="simulated",
        spatial_coverage="Selected Waterbodies (NDWI Demo)",
        crs="EPSG:4326",
        processing_steps="Simulated NDWI area estimates including a 62% cloud-cover scene to demonstrate FR-40 warning.",
        notes="Estimates reflect surface water area only, NOT water volume (FR-41).",
    )
    db.add_all([src_osm_vpm, src_osm_py, src_rain, src_gw, src_sat])
    db.flush()

    # Load REAL district boundaries from data/processed/
    vpm_b = _load_json(PROC_DIR / "villupuram_boundary_osm.geojson")
    py_b = _load_json(PROC_DIR / "puducherry_boundary_osm.geojson")

    dist_vpm = Area(
        name="Villupuram District",
        level="district",
        geometry=json.dumps(vpm_b["geometry"]) if vpm_b else None,
        population=None,
        population_year=None,
        source_id=src_osm_vpm.id,
    )
    dist_py = Area(
        name="Puducherry District",
        level="district",
        geometry=json.dumps(py_b["geometry"]) if py_b else None,
        population=None,
        population_year=None,
        source_id=src_osm_py.id,
    )
    db.add_all([dist_vpm, dist_py])
    db.flush()

    # Load sub-areas (blocks/communes)
    blk_vpm_gingee = Area(name="Gingee (Villupuram)", level="block", parent_id=dist_vpm.id, source_id=src_osm_vpm.id)
    blk_vpm_tdv = Area(name="Tindivanam (Villupuram)", level="block", parent_id=dist_vpm.id, source_id=src_osm_vpm.id)
    blk_vpm_vkv = Area(name="Vikravandi (Villupuram)", level="block", parent_id=dist_vpm.id, source_id=src_osm_vpm.id)
    blk_vpm_vnr = Area(name="Vanur (Villupuram)", level="block", parent_id=dist_vpm.id, source_id=src_osm_vpm.id)

    blk_py_main = Area(name="Puducherry Town (Puducherry)", level="block", parent_id=dist_py.id, source_id=src_osm_py.id)
    blk_py_bahour = Area(name="Bahour (Puducherry)", level="block", parent_id=dist_py.id, source_id=src_osm_py.id)
    blk_py_oulgaret = Area(name="Oulgaret (Puducherry)", level="block", parent_id=dist_py.id, source_id=src_osm_py.id)
    db.add_all([blk_vpm_gingee, blk_vpm_tdv, blk_vpm_vkv, blk_vpm_vnr, blk_py_main, blk_py_bahour, blk_py_oulgaret])
    db.flush()

    # Load REAL named waterbodies from Overpass GeoJSON files
    seeded_wbs_vpm = []
    seeded_wbs_py = []

    for slug, parent_area, src, bucket in [
        ("villupuram", dist_vpm, src_osm_vpm, seeded_wbs_vpm),
        ("puducherry", dist_py, src_osm_py, seeded_wbs_py),
    ]:
        wb_fc = _load_json(PROC_DIR / f"{slug}_waterbodies_osm.geojson")
        if not wb_fc:
            continue
        for feat in wb_fc.get("features", []):
            props = feat.get("properties") or {}
            wb = Waterbody(
                source_feature_id=props.get("source_feature_id"),
                name=(props.get("name") or "Unnamed").strip() or "Unnamed",
                type=(props.get("type") or "tank").lower(),
                area_ha=props.get("area_ha"),
                geometry=json.dumps(feat["geometry"]),
                area_id=parent_area.id,
                source_id=src.id,
                observed_on=today,
            )
            db.add(wb)
            bucket.append(wb)
    db.flush()

    # Monitoring stations (Sample/Simulated) for BOTH regions
    st_rf_vpm1 = Station(
        code="SIM-RF-VPM-01",
        name="Villupuram Central Rain Gauge (Sample)",
        station_type="rainfall",
        latitude=11.9401,
        longitude=79.4861,
        area_id=blk_vpm_vkv.id,
        source_id=src_rain.id,
    )
    st_rf_vpm2 = Station(
        code="SIM-RF-TDV-02",
        name="Tindivanam Rain Gauge (Sample)",
        station_type="rainfall",
        latitude=12.2304,
        longitude=79.6502,
        area_id=blk_vpm_tdv.id,
        source_id=src_rain.id,
    )
    st_rf_py1 = Station(
        code="SIM-RF-PY-01",
        name="Puducherry Town Rain Gauge (Sample)",
        station_type="rainfall",
        latitude=11.9341,
        longitude=79.8306,
        area_id=blk_py_main.id,
        source_id=src_rain.id,
    )
    st_rf_py2 = Station(
        code="SIM-RF-BHR-02",
        name="Bahour Rain Gauge (Sample)",
        station_type="rainfall",
        latitude=11.8065,
        longitude=79.7408,
        area_id=blk_py_bahour.id,
        source_id=src_rain.id,
    )

    st_gw_vpm1 = Station(
        code="SIM-GW-VNR-01",
        name="Vanur Piezometer (Simulated)",
        station_type="groundwater",
        latitude=12.0250,
        longitude=79.7350,
        area_id=blk_vpm_vnr.id,
        source_id=src_gw.id,
    )
    st_gw_vpm2 = Station(
        code="SIM-GW-GNG-02",
        name="Gingee Borewell (Simulated - 3yr)",
        station_type="groundwater",
        latitude=12.2530,
        longitude=79.4170,
        area_id=blk_vpm_gingee.id,
        source_id=src_gw.id,
    )
    st_gw_py1 = Station(
        code="SIM-GW-PY-01",
        name="Oulgaret Piezometer (Simulated)",
        station_type="groundwater",
        latitude=11.9465,
        longitude=79.7795,
        area_id=blk_py_oulgaret.id,
        source_id=src_gw.id,
    )
    st_gw_py2 = Station(
        code="SIM-GW-BHR-02",
        name="Bahour Observation Well (Simulated)",
        station_type="groundwater",
        latitude=11.8120,
        longitude=79.7460,
        area_id=blk_py_bahour.id,
        source_id=src_gw.id,
    )

    db.add_all([
        st_rf_vpm1, st_rf_vpm2, st_rf_py1, st_rf_py2,
        st_gw_vpm1, st_gw_vpm2, st_gw_py1, st_gw_py2,
    ])
    db.flush()

    # Rainfall observations (with intentional null gaps for FR-33)
    rain_rows = [
        # Villupuram
        (st_rf_vpm1.id, date(2026, 7, 1), 86.0, 92.0),
        (st_rf_vpm1.id, date(2026, 8, 1), 118.0, 128.0),
        (st_rf_vpm1.id, date(2026, 9, 1), None, 134.0),  # gap
        (st_rf_vpm1.id, date(2026, 10, 1), 192.0, 215.0),
        (st_rf_vpm1.id, date(2026, 11, 1), 245.0, 260.0),
        (st_rf_vpm1.id, date(2026, 12, 1), 64.0, 98.0),
        (st_rf_vpm2.id, date(2026, 7, 1), 74.0, 88.0),
        (st_rf_vpm2.id, date(2026, 8, 1), 104.0, 122.0),
        (st_rf_vpm2.id, date(2026, 9, 1), 112.0, 130.0),
        (st_rf_vpm2.id, date(2026, 10, 1), 178.0, 210.0),
        (st_rf_vpm2.id, date(2026, 11, 1), 210.0, 255.0),
        (st_rf_vpm2.id, date(2026, 12, 1), 52.0, 95.0),
        # Puducherry
        (st_rf_py1.id, date(2026, 7, 1), 78.0, 84.0),
        (st_rf_py1.id, date(2026, 8, 1), 112.0, 120.0),
        (st_rf_py1.id, date(2026, 9, 1), 124.0, 132.0),
        (st_rf_py1.id, date(2026, 10, 1), None, 224.0),  # gap
        (st_rf_py1.id, date(2026, 11, 1), 298.0, 310.0),
        (st_rf_py1.id, date(2026, 12, 1), 94.0, 115.0),
        (st_rf_py2.id, date(2026, 7, 1), 72.0, 80.0),
        (st_rf_py2.id, date(2026, 8, 1), 108.0, 118.0),
        (st_rf_py2.id, date(2026, 9, 1), 118.0, 128.0),
        (st_rf_py2.id, date(2026, 10, 1), 205.0, 220.0),
        (st_rf_py2.id, date(2026, 11, 1), 276.0, 295.0),
        (st_rf_py2.id, date(2026, 12, 1), 82.0, 110.0),
    ]
    for st_id, d, val, norm in rain_rows:
        db.add(
            RainfallObservation(
                station_id=st_id,
                observed_on=d,
                rainfall_mm=val,
                normal_mm=norm,
                unit="mm",
                source_id=src_rain.id,
            )
        )

    # Groundwater observations (BR-04 trend checks)
    gw_sets = [
        (st_gw_vpm1.id, [(2021, 6.2), (2022, 6.5), (2023, 6.9), (2024, 7.2), (2025, 7.6), (2026, 8.1)]),
        (st_gw_vpm2.id, [(2024, 5.4), (2025, 5.8), (2026, 5.6)]),  # 3yr -> insufficient
        (st_gw_py1.id, [(2021, 7.8), (2022, 7.9), (2023, 8.0), (2024, 7.9), (2025, 8.0), (2026, 7.9)]),  # stable
        (st_gw_py2.id, [(2021, 6.8), (2022, 6.5), (2023, 6.2), (2024, 5.9), (2025, 5.7), (2026, 5.4)]),  # recovering
    ]
    for st_id, pts in gw_sets:
        for yr, depth in pts:
            db.add(
                GroundwaterObservation(
                    station_id=st_id,
                    observed_on=date(yr, 11, 15),
                    depth_mbgl=depth,
                    unit="mbgl",
                    source_id=src_gw.id,
                )
            )

    # Satellite observations attached to real OSM waterbodies (clearly simulated)
    if seeded_wbs_vpm:
        wb0 = seeded_wbs_vpm[0]
        base = wb0.area_ha or 100.0
        db.add_all([
            SatelliteObservation(
                waterbody_id=wb0.id, acquired_on=date(2025, 11, 10),
                sensor="Sentinel-2 MSI (Simulated)", resolution_m=10.0, cloud_percent=6.0,
                water_area_ha=round(base * 0.92, 1), method="NDWI (B3/B8)", quality_flag="clear",
                notes="Simulated post-monsoon baseline scene.", source_id=src_sat.id,
            ),
            SatelliteObservation(
                waterbody_id=wb0.id, acquired_on=date(2026, 5, 14),
                sensor="Sentinel-2 MSI (Simulated)", resolution_m=10.0, cloud_percent=4.0,
                water_area_ha=round(base * 0.64, 1), method="NDWI (B3/B8)", quality_flag="clear",
                notes="Simulated dry-season clear scene.", source_id=src_sat.id,
            ),
            SatelliteObservation(
                waterbody_id=wb0.id, acquired_on=date(2026, 10, 22),
                sensor="Sentinel-2 MSI (Simulated)", resolution_m=20.0, cloud_percent=62.0,
                water_area_ha=round(base * 0.45, 1), method="MNDWI (B3/B11 resampled)", quality_flag="cloud_affected",
                notes="WARNING: 62% cloud cover over waterbody boundary; excluded from automated change calculation.",
                source_id=src_sat.id,
            ),
        ])
    if seeded_wbs_py:
        wbp = seeded_wbs_py[0]
        base_p = wbp.area_ha or 100.0
        db.add_all([
            SatelliteObservation(
                waterbody_id=wbp.id, acquired_on=date(2025, 11, 10),
                sensor="Sentinel-2 MSI (Simulated)", resolution_m=10.0, cloud_percent=7.0,
                water_area_ha=round(base_p * 0.90, 1), method="NDWI (B3/B8)", quality_flag="clear",
                notes="Simulated post-monsoon baseline scene for Puducherry.", source_id=src_sat.id,
            ),
            SatelliteObservation(
                waterbody_id=wbp.id, acquired_on=date(2026, 11, 12),
                sensor="Sentinel-2 MSI (Simulated)", resolution_m=10.0, cloud_percent=9.0,
                water_area_ha=round(base_p * 0.81, 1), method="NDWI (B3/B8)", quality_flag="clear",
                notes="Simulated recent clear scene for Puducherry.", source_id=src_sat.id,
            ),
        ])

    # Sample community shortage reports across both regions
    db.add_all([
        ShortageReport(
            area_id=blk_vpm_gingee.id,
            area_text="Gingee (Villupuram · Sample)",
            category="Empty public water tank",
            description="Sample report: overhead community tank has been dry since morning supply window.",
            shortage_date=date(2026, 12, 20),
            latitude=12.2535, longitude=79.4182,
            status="verified",
            tracking_hash=hash_tracking_code(generate_tracking_code()),
        ),
        ShortageReport(
            area_id=blk_vpm_vnr.id,
            area_text="Vanur (Villupuram · Sample)",
            category="Water scarcity",
            description="Sample report: reduced piped water pressure for two consecutive days.",
            shortage_date=date(2026, 12, 22),
            latitude=12.0221, longitude=79.7311,
            status="verified",
            tracking_hash=hash_tracking_code(generate_tracking_code()),
        ),
        ShortageReport(
            area_id=blk_py_bahour.id,
            area_text="Bahour (Puducherry · Sample)",
            category="Low groundwater / borewell dry",
            description="Sample report: community handpump yield dropped noticeably this week.",
            shortage_date=date(2026, 12, 23),
            latitude=11.8070, longitude=79.7420,
            status="verified",
            tracking_hash=hash_tracking_code(generate_tracking_code()),
        ),
        ShortageReport(
            area_id=blk_py_oulgaret.id,
            area_text="Oulgaret (Puducherry · Sample)",
            category="Damaged pipeline",
            description="Sample report: minor leak reported near street valve (pending admin verification).",
            shortage_date=date(2026, 12, 26),
            latitude=11.9460, longitude=79.7810,
            status="pending",
            tracking_hash=hash_tracking_code(generate_tracking_code()),
        ),
    ])
    db.commit()
