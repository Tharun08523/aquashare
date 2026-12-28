"""Seed clearly labelled sample/simulated demonstration data for Villupuram district.

HONESTY RULES (BR-01, BR-05):
- Every seeded dataset is explicitly labelled 'sample' or 'simulated', NEVER 'actual'.
- No fabricated values are presented as official government observations.
- Demo user accounts use env vars if set, with local dev-only fallbacks never intended for production.
"""

import json
import os
from datetime import date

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


def seed_sample_datasets(db: Session) -> None:
    """Populate small, clearly labelled sample/simulated datasets for MVP demonstration."""
    if db.query(DataSource).count() > 0:
        return

    src_wb = DataSource(
        title="Villupuram Sample Waterbodies (GeoJSON Demo)",
        publisher="AquaShare Sample Generator",
        url="https://tngis.tn.gov.in/ (awaiting official import)",
        licence="Demonstration Sample Only — Not Official Data",
        observed_from=date(2026, 12, 1),
        observed_to=date(2026, 12, 24),
        downloaded_on=date(2026, 12, 24),
        data_type="sample",
        spatial_coverage="Villupuram District (Schematic Sample)",
        crs="EPSG:4326",
        processing_steps="Hand-authored schematic polygons/points for UI & GIS workflow demonstration.",
        notes="Awaiting official TNGIS / Bhuvan / India-WRIS GeoJSON import.",
    )
    src_rain = DataSource(
        title="Villupuram Sample Rainfall Series (Demo)",
        publisher="AquaShare Sample Generator",
        url="https://mausam.imd.gov.in/ (awaiting official import)",
        licence="Demonstration Sample Only — Not Official Data",
        observed_from=date(2026, 7, 1),
        observed_to=date(2026, 12, 18),
        downloaded_on=date(2026, 12, 20),
        data_type="sample",
        spatial_coverage="Selected Villupuram Blocks (Sample)",
        crs="EPSG:4326",
        processing_steps="Includes one intentional null gap (2026-09-01) to prove missing values are never silently filled.",
        notes="Replace with IMD / India-WRIS CSV via Admin Imports.",
    )
    src_gw = DataSource(
        title="Villupuram Simulated Groundwater Levels (Demo)",
        publisher="AquaShare Sample Generator",
        url="https://cgwb.gov.in/ (awaiting official import)",
        licence="Demonstration Simulated Data Only — Not Official Data",
        observed_from=date(2021, 11, 15),
        observed_to=date(2026, 11, 15),
        downloaded_on=date(2026, 12, 20),
        data_type="simulated",
        spatial_coverage="Selected Villupuram Blocks (Simulated)",
        crs="EPSG:4326",
        processing_steps="Six-year post-monsoon series on Vanur & Tindivanam demo stations to test BR-04 trend check; 3-year series on Gingee to test insufficient-history state.",
        notes="Measured in metres below ground level (mbgl): larger number = lower water table.",
    )
    src_sat = DataSource(
        title="Sentinel-2 Surface Water Spread (Simulated Demo)",
        publisher="AquaShare Sample Generator",
        url="https://dataspace.copernicus.eu/ (awaiting official processing)",
        licence="Demonstration Simulated Data Only — Not Official Data",
        observed_from=date(2025, 11, 10),
        observed_to=date(2026, 11, 12),
        downloaded_on=date(2026, 12, 22),
        data_type="simulated",
        spatial_coverage="Sample Waterbodies (NDWI Demo)",
        crs="EPSG:4326",
        processing_steps="Simulated NDWI area estimates including a 62% cloud-cover scene to demonstrate FR-40 exclusion/warning.",
        notes="Estimates reflect surface water area only, NOT water volume (FR-41).",
    )
    db.add_all([src_wb, src_rain, src_gw, src_sat])
    db.flush()

    # District & sample blocks
    district_poly = {
        "type": "Polygon",
        "coordinates": [
            [
                [79.10, 11.78],
                [79.68, 11.76],
                [79.88, 12.02],
                [79.82, 12.38],
                [79.35, 12.42],
                [79.08, 12.14],
                [79.10, 11.78],
            ]
        ],
    }
    dist = Area(
        name="Villupuram District",
        level="district",
        geometry=json.dumps(district_poly),
        population=None,
        population_year=None,
        source_id=src_wb.id,
    )
    db.add(dist)
    db.flush()

    blocks = [
        Area(name="Gingee (Sample)", level="block", parent_id=dist.id, population=None, source_id=src_wb.id),
        Area(name="Tindivanam (Sample)", level="block", parent_id=dist.id, population=None, source_id=src_wb.id),
        Area(name="Vikravandi (Sample)", level="block", parent_id=dist.id, population=None, source_id=src_wb.id),
        Area(name="Vanur (Sample)", level="block", parent_id=dist.id, population=None, source_id=src_wb.id),
        Area(name="Kandamangalam (Sample)", level="block", parent_id=dist.id, population=None, source_id=src_wb.id),
    ]
    db.add_all(blocks)
    db.flush()

    # Schematic waterbodies (explicitly labelled Sample; one Unnamed to verify FR-10)
    wb_list = [
        Waterbody(
            source_feature_id="SAMPLE-WB-001",
            name="Gingee Tank (Sample)",
            type="tank",
            area_ha=42.5,
            geometry=json.dumps({
                "type": "Polygon",
                "coordinates": [[[79.40, 12.24], [79.43, 12.24], [79.43, 12.27], [79.40, 12.27], [79.40, 12.24]]],
            }),
            area_id=blocks[0].id,
            source_id=src_wb.id,
            observed_on=date(2026, 12, 24),
        ),
        Waterbody(
            source_feature_id="SAMPLE-WB-002",
            name="Tindivanam Lake (Sample)",
            type="lake",
            area_ha=68.2,
            geometry=json.dumps({
                "type": "Polygon",
                "coordinates": [[[79.64, 12.22], [79.68, 12.22], [79.68, 12.25], [79.64, 12.25], [79.64, 12.22]]],
            }),
            area_id=blocks[1].id,
            source_id=src_wb.id,
            observed_on=date(2026, 12, 24),
        ),
        Waterbody(
            source_feature_id="SAMPLE-WB-003",
            name="Vikravandi Basin (Sample)",
            type="reservoir",
            area_ha=54.0,
            geometry=json.dumps({
                "type": "Polygon",
                "coordinates": [[[79.52, 12.02], [79.56, 12.02], [79.56, 12.05], [79.52, 12.05], [79.52, 12.02]]],
            }),
            area_id=blocks[2].id,
            source_id=src_wb.id,
            observed_on=date(2026, 12, 24),
        ),
        Waterbody(
            source_feature_id="SAMPLE-WB-004",
            name="Vanur Pond (Sample)",
            type="pond",
            area_ha=12.4,
            geometry=json.dumps({"type": "Point", "coordinates": [79.73, 12.01]}),
            area_id=blocks[3].id,
            source_id=src_wb.id,
            observed_on=date(2026, 12, 24),
        ),
        Waterbody(
            source_feature_id="SAMPLE-WB-005",
            name="Unnamed",  # Demonstrates FR-10
            type="pond",
            area_ha=6.8,
            geometry=json.dumps({"type": "Point", "coordinates": [79.61, 11.90]}),
            area_id=blocks[4].id,
            source_id=src_wb.id,
            observed_on=date(2026, 12, 24),
        ),
    ]
    db.add_all(wb_list)
    db.flush()

    # Monitoring stations
    rain_st1 = Station(
        code="SIM-RF-VPM-01",
        name="Villupuram Central Rain Gauge (Sample)",
        station_type="rainfall",
        latitude=11.9401,
        longitude=79.4861,
        area_id=blocks[2].id,
        source_id=src_rain.id,
    )
    rain_st2 = Station(
        code="SIM-RF-TDV-02",
        name="Tindivanam Rain Gauge (Sample)",
        station_type="rainfall",
        latitude=12.2304,
        longitude=79.6502,
        area_id=blocks[1].id,
        source_id=src_rain.id,
    )
    gw_st1 = Station(
        code="SIM-GW-VNR-01",
        name="Vanur Piezometer (Simulated)",
        station_type="groundwater",
        latitude=12.0250,
        longitude=79.7350,
        area_id=blocks[3].id,
        source_id=src_gw.id,
    )
    gw_st2 = Station(
        code="SIM-GW-GNG-02",
        name="Gingee Borewell (Simulated - 3yr)",
        station_type="groundwater",
        latitude=12.2530,
        longitude=79.4170,
        area_id=blocks[0].id,
        source_id=src_gw.id,
    )
    db.add_all([rain_st1, rain_st2, gw_st1, gw_st2])
    db.flush()

    # Rainfall series (with intentional null gap on 2026-09-01 to verify FR-33)
    rain_data = [
        (rain_st1.id, date(2026, 7, 1), 86.0, 92.0),
        (rain_st1.id, date(2026, 8, 1), 118.0, 128.0),
        (rain_st1.id, date(2026, 9, 1), None, 134.0),  # Intentional gap!
        (rain_st1.id, date(2026, 10, 1), 192.0, 215.0),
        (rain_st1.id, date(2026, 11, 1), 245.0, 260.0),
        (rain_st1.id, date(2026, 12, 1), 64.0, 98.0),
        (rain_st2.id, date(2026, 7, 1), 74.0, 88.0),
        (rain_st2.id, date(2026, 8, 1), 104.0, 122.0),
        (rain_st2.id, date(2026, 9, 1), 112.0, 130.0),
        (rain_st2.id, date(2026, 10, 1), 178.0, 210.0),
        (rain_st2.id, date(2026, 11, 1), 210.0, 255.0),
        (rain_st2.id, date(2026, 12, 1), 52.0, 95.0),
    ]
    for st_id, d, val, norm in rain_data:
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

    # Groundwater series: Vanur has 6 years (eligible for BR-04 trend -> declining)
    gw_vanur = [
        (date(2021, 11, 15), 6.2),
        (date(2022, 11, 15), 6.5),
        (date(2023, 11, 15), 6.9),
        (date(2024, 11, 15), 7.2),
        (date(2025, 11, 15), 7.6),
        (date(2026, 11, 15), 8.1),
    ]
    for d, val in gw_vanur:
        db.add(
            GroundwaterObservation(
                station_id=gw_st1.id,
                observed_on=d,
                depth_mbgl=val,
                unit="mbgl",
                source_id=src_gw.id,
            )
        )

    # Gingee has only 3 years (ineligible under BR-04 -> insufficient history)
    gw_gingee = [
        (date(2024, 11, 15), 5.4),
        (date(2025, 11, 15), 5.8),
        (date(2026, 11, 15), 5.6),
    ]
    for d, val in gw_gingee:
        db.add(
            GroundwaterObservation(
                station_id=gw_st2.id,
                observed_on=d,
                depth_mbgl=val,
                unit="mbgl",
                source_id=src_gw.id,
            )
        )

    # Satellite surface-water observations (including cloud-affected record for FR-40 / TC-12)
    sat_data = [
        SatelliteObservation(
            waterbody_id=wb_list[0].id,
            acquired_on=date(2025, 11, 10),
            sensor="Sentinel-2 MSI (Simulated)",
            resolution_m=10.0,
            cloud_percent=6.0,
            water_area_ha=39.4,
            method="NDWI (B3/B8)",
            quality_flag="clear",
            notes="Clear post-monsoon scene (simulated sample).",
            source_id=src_sat.id,
        ),
        SatelliteObservation(
            waterbody_id=wb_list[0].id,
            acquired_on=date(2026, 5, 14),
            sensor="Sentinel-2 MSI (Simulated)",
            resolution_m=10.0,
            cloud_percent=4.0,
            water_area_ha=24.8,
            method="NDWI (B3/B8)",
            quality_flag="clear",
            notes="Dry-season clear scene (simulated sample).",
            source_id=src_sat.id,
        ),
        SatelliteObservation(
            waterbody_id=wb_list[0].id,
            acquired_on=date(2026, 10, 22),
            sensor="Sentinel-2 MSI (Simulated)",
            resolution_m=20.0,
            cloud_percent=62.0,
            water_area_ha=18.2,
            method="MNDWI (B3/B11 resampled)",
            quality_flag="cloud_affected",
            notes="WARNING: 62% cloud cover over waterbody boundary; excluded from automated change calculation.",
            source_id=src_sat.id,
        ),
        SatelliteObservation(
            waterbody_id=wb_list[1].id,
            acquired_on=date(2025, 11, 10),
            sensor="Sentinel-2 MSI (Simulated)",
            resolution_m=10.0,
            cloud_percent=8.0,
            water_area_ha=61.0,
            method="NDWI (B3/B8)",
            quality_flag="clear",
            notes="Clear baseline scene (simulated sample).",
            source_id=src_sat.id,
        ),
        SatelliteObservation(
            waterbody_id=wb_list[1].id,
            acquired_on=date(2026, 11, 12),
            sensor="Sentinel-2 MSI (Simulated)",
            resolution_m=10.0,
            cloud_percent=11.0,
            water_area_ha=53.5,
            method="NDWI (B3/B8)",
            quality_flag="clear",
            notes="Clear recent scene (simulated sample).",
            source_id=src_sat.id,
        ),
    ]
    db.add_all(sat_data)

    # Sample shortage reports (2 verified, 1 pending)
    db.add_all(
        [
            ShortageReport(
                area_id=blocks[0].id,
                area_text="Gingee (Sample Ward)",
                category="Empty public water tank",
                description="Sample report: overhead community tank has been dry since morning supply window.",
                shortage_date=date(2026, 12, 20),
                latitude=12.2535,
                longitude=79.4182,
                status="verified",
                tracking_hash=hash_tracking_code(generate_tracking_code()),
            ),
            ShortageReport(
                area_id=blocks[3].id,
                area_text="Vanur (Sample Hamlet)",
                category="Water scarcity",
                description="Sample report: reduced piped water pressure for two consecutive days.",
                shortage_date=date(2026, 12, 22),
                latitude=12.0221,
                longitude=79.7311,
                status="verified",
                tracking_hash=hash_tracking_code(generate_tracking_code()),
            ),
            ShortageReport(
                area_id=blocks[2].id,
                area_text="Vikravandi (Sample Street)",
                category="Damaged pipeline",
                description="Sample report: minor leak reported near main junction valve (pending review).",
                shortage_date=date(2026, 12, 26),
                latitude=12.0352,
                longitude=79.5418,
                status="pending",
                tracking_hash=hash_tracking_code(generate_tracking_code()),
            ),
        ]
    )
    db.commit()
