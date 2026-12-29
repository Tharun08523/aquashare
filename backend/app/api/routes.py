"""AquaShare REST API v1 routes implementing SRS Section 17."""

import json
from datetime import date, datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    Query,
    Request,
    UploadFile,
    status,
)
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.api.deps import (
    get_client_ip,
    log_audit,
    login_rate_limiter,
    report_rate_limiter,
    require_admin,
    require_analyst_or_admin,
)
from app.core.config import settings
from app.core.database import get_db
from app.core.security import (
    create_access_token,
    generate_tracking_code,
    hash_tracking_code,
    verify_password,
)
from app.models.entities import (
    AllocationScenario,
    Area,
    AuditLog,
    DataSource,
    DroughtResult,
    GroundwaterObservation,
    RainfallObservation,
    ReportReview,
    SatelliteObservation,
    ShortageReport,
    Station,
    User,
    Waterbody,
)
from app.schemas.schemas import (
    AdminReportOut,
    AllocationCreateRequest,
    AllocationReviewRequest,
    DataSourceOut,
    DroughtCalculateRequest,
    LoginRequest,
    PublicReportOut,
    ReportCreate,
    ReportCreateResponse,
    ReportReviewUpdate,
    ReportTrackRequest,
    ReportTrackResponse,
    TokenResponse,
    UserSummary,
)
from app.services.calculations import (
    calculate_agricultural_indicator,
    calculate_fair_allocation,
    calculate_hydrological_indicator,
    calculate_meteorological_indicator,
    evaluate_groundwater_trend,
)
from app.services.importer import run_import

router = APIRouter(prefix=settings.api_prefix)


def _approx_coord(val: Optional[float]) -> Optional[float]:
    """Round coordinates to ~1 km precision for public privacy (FR-28 / BR-07)."""
    if val is None:
        return None
    return round(val, 2)


REGION_MAP = {
    "villupuram": {"label": "Villupuram District, TN", "match": "villupuram", "center": [12.06, 79.52], "zoom": 10},
    "puducherry": {"label": "Puducherry District", "match": "puducherry", "center": [11.93, 79.77], "zoom": 11},
}


def _region_area_ids(db: Session, region: Optional[str]) -> Optional[List[int]]:
    """Return all area IDs (district + child blocks) matching a region slug, or None for all."""
    if not region or region.lower() == "all":
        return None
    slug = region.lower().strip()
    meta = REGION_MAP.get(slug)
    if not meta:
        return None
    keyword = meta["match"]
    districts = db.query(Area.id).filter(
        Area.level == "district", Area.name.ilike(f"%{keyword}%")
    ).all()
    d_ids = [d[0] for d in districts]
    if not d_ids:
        return []
    children = db.query(Area.id).filter(Area.parent_id.in_(d_ids)).all()
    return d_ids + [c[0] for c in children]


# --- Health & Regions ---
@router.get("/health", tags=["System"])
def health_check():
    return {
        "status": "ok",
        "service": settings.app_name,
        "version": settings.app_version,
        "env": settings.env,
    }


@router.get("/regions", tags=["GIS"])
def list_regions():
    return [
        {"slug": "all", "label": "All Regions (Villupuram & Puducherry)", "center": [11.99, 79.64], "zoom": 10},
        {"slug": "villupuram", **REGION_MAP["villupuram"]},
        {"slug": "puducherry", **REGION_MAP["puducherry"]},
    ]


# --- Auth ---
@router.post("/auth/login", response_model=TokenResponse, tags=["Auth"])
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    login_rate_limiter.check(f"login:{get_client_ip(request)}")
    user = db.query(User).filter(User.username == payload.username.strip()).first()
    if not user or not user.active or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password.",
        )
    token = create_access_token(subject=user.username, role=user.role, user_id=user.id)
    log_audit(db, user, "login", "users", str(user.id))
    db.commit()
    return TokenResponse(
        access_token=token,
        user=UserSummary.model_validate(user),
    )


# --- Dashboard Summary (FR-01 to FR-07, BR-05) ---
@router.get("/dashboard/summary", tags=["Dashboard"])
def dashboard_summary(
    region: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    area_ids = _region_area_ids(db, region)
    active_sources = db.query(DataSource).filter(DataSource.is_withdrawn.is_(False)).all()
    actual_source_ids = [s.id for s in active_sources if s.data_type == "actual"]
    sample_source_ids = [s.id for s in active_sources if s.data_type in ("sample", "simulated")]

    def _source_types(ids: List[int]) -> List[str]:
        return sorted({s.data_type for s in active_sources if s.id in ids})

    # Waterbodies
    wb_q_base = db.query(Waterbody)
    if area_ids is not None:
        wb_q_base = wb_q_base.filter(Waterbody.area_id.in_(area_ids)) if area_ids else wb_q_base.filter(Waterbody.id == -1)

    wb_actual = (
        wb_q_base.filter(Waterbody.source_id.in_(actual_source_ids)).count()
        if actual_source_ids else 0
    )
    wb_sample = (
        wb_q_base.filter(Waterbody.source_id.in_(sample_source_ids)).count()
        if sample_source_ids else 0
    )
    wb_total = wb_actual + wb_sample
    wb_src_ids = [r[0] for r in wb_q_base.with_entities(Waterbody.source_id).distinct().all()]
    wb_sources = [s.title for s in active_sources if s.id in wb_src_ids]
    wb_last_date = wb_q_base.with_entities(func.max(Waterbody.observed_on)).scalar()

    # Stations scoped to region
    st_q = db.query(Station.id)
    if area_ids is not None:
        st_q = st_q.filter(Station.area_id.in_(area_ids)) if area_ids else st_q.filter(Station.id == -1)
    scoped_station_ids = [r[0] for r in st_q.all()]

    # Rainfall
    rf_q = db.query(RainfallObservation).filter(
        RainfallObservation.source_id.in_([s.id for s in active_sources])
    ) if active_sources else db.query(RainfallObservation).filter(RainfallObservation.id == -1)
    if area_ids is not None:
        rf_q = rf_q.filter(RainfallObservation.station_id.in_(scoped_station_ids)) if scoped_station_ids else rf_q.filter(RainfallObservation.id == -1)

    rf_count = rf_q.count()
    rf_actual_count = rf_q.filter(RainfallObservation.source_id.in_(actual_source_ids)).count() if actual_source_ids else 0
    rf_min_date, rf_max_date = rf_q.with_entities(
        func.min(RainfallObservation.observed_on), func.max(RainfallObservation.observed_on)
    ).one()
    rf_src_ids = [r[0] for r in rf_q.with_entities(RainfallObservation.source_id).distinct().all()]

    rf_latest_avg = None
    if rf_count > 0:
        rows = rf_q.with_entities(RainfallObservation.rainfall_mm, RainfallObservation.normal_mm).filter(
            RainfallObservation.rainfall_mm.isnot(None)
        ).all()
        if rows:
            total_actual = sum(r[0] for r in rows)
            norm_vals = [r[1] for r in rows if r[1] is not None]
            total_norm = sum(norm_vals) if len(norm_vals) == len(rows) and sum(norm_vals) > 0 else None
            departure_pct = (
                round(((total_actual - total_norm) / total_norm) * 100.0, 1)
                if total_norm else None
            )
            rf_latest_avg = {
                "total_mm": round(total_actual, 1),
                "normal_mm": round(total_norm, 1) if total_norm else None,
                "departure_pct": departure_pct,
            }

    # Groundwater
    gw_q = db.query(GroundwaterObservation).filter(
        GroundwaterObservation.source_id.in_([s.id for s in active_sources])
    ) if active_sources else db.query(GroundwaterObservation).filter(GroundwaterObservation.id == -1)
    if area_ids is not None:
        gw_q = gw_q.filter(GroundwaterObservation.station_id.in_(scoped_station_ids)) if scoped_station_ids else gw_q.filter(GroundwaterObservation.id == -1)

    gw_count = gw_q.count()
    gw_actual_count = gw_q.filter(GroundwaterObservation.source_id.in_(actual_source_ids)).count() if actual_source_ids else 0
    gw_min_date, gw_max_date = gw_q.with_entities(
        func.min(GroundwaterObservation.observed_on), func.max(GroundwaterObservation.observed_on)
    ).one()
    gw_src_ids = [r[0] for r in gw_q.with_entities(GroundwaterObservation.source_id).distinct().all()]
    gw_latest_depth = None
    if gw_count > 0 and gw_max_date:
        latest_depths = (
            gw_q.with_entities(GroundwaterObservation.depth_mbgl)
            .filter(
                GroundwaterObservation.observed_on == gw_max_date,
                GroundwaterObservation.depth_mbgl.isnot(None),
            )
            .all()
        )
        if latest_depths:
            gw_latest_depth = round(sum(d[0] for d in latest_depths) / len(latest_depths), 2)

    # Shortage reports counts (publicly safe, no personal details)
    rep_q = db.query(ShortageReport)
    if area_ids is not None:
        slug = (region or "").lower().strip()
        rep_q = rep_q.filter(
            (ShortageReport.area_id.in_(area_ids)) | (ShortageReport.area_text.ilike(f"%{slug}%"))
        )
    pending_reports = rep_q.filter(ShortageReport.status == "pending").count()
    verified_reports = rep_q.filter(ShortageReport.status == "verified").count()
    resolved_reports = rep_q.filter(ShortageReport.status == "resolved").count()

    # Satellite observations
    sat_q = db.query(SatelliteObservation)
    if area_ids is not None:
        scoped_wb_ids = [r[0] for r in wb_q_base.with_entities(Waterbody.id).all()]
        sat_q = sat_q.filter(SatelliteObservation.waterbody_id.in_(scoped_wb_ids)) if scoped_wb_ids else sat_q.filter(SatelliteObservation.id == -1)
    sat_count = sat_q.count()
    sat_cloud_warn = sat_q.filter(SatelliteObservation.quality_flag == "cloud_affected").count()

    has_non_actual = len(sample_source_ids) > 0 and len(actual_source_ids) == 0

    return {
        "region": (region or "all").lower(),
        "has_any_data": (wb_total + rf_count + gw_count + pending_reports + verified_reports) > 0,
        "demo_banner_active": has_non_actual,
        "waterbodies": {
            "total": wb_total,
            "actual_count": wb_actual,
            "sample_or_simulated_count": wb_sample,
            "last_updated": wb_last_date.isoformat() if wb_last_date else None,
            "sources": wb_sources,
            "data_types": _source_types(wb_src_ids),
        },
        "rainfall": {
            "observation_count": rf_count,
            "actual_count": rf_actual_count,
            "date_from": rf_min_date.isoformat() if rf_min_date else None,
            "date_to": rf_max_date.isoformat() if rf_max_date else None,
            "summary": rf_latest_avg,
            "data_types": _source_types(rf_src_ids),
            "sources": [s.title for s in active_sources if s.id in rf_src_ids],
        },
        "groundwater": {
            "observation_count": gw_count,
            "actual_count": gw_actual_count,
            "date_from": gw_min_date.isoformat() if gw_min_date else None,
            "date_to": gw_max_date.isoformat() if gw_max_date else None,
            "latest_avg_depth_mbgl": gw_latest_depth,
            "unit": "mbgl",
            "direction_note": "Larger mbgl value = lower water table.",
            "data_types": _source_types(gw_src_ids),
            "sources": [s.title for s in active_sources if s.id in gw_src_ids],
        },
        "reports": {
            "pending_count": pending_reports,
            "verified_count": verified_reports,
            "resolved_count": resolved_reports,
        },
        "satellite": {
            "observation_count": sat_count,
            "cloud_affected_count": sat_cloud_warn,
            "note": "Surface water area estimates only — NOT water volume.",
        },
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }


# --- Areas (for district boundary on map) ---
@router.get("/areas", tags=["GIS"])
def list_areas(
    level: Optional[str] = None,
    region: Optional[str] = None,
    db: Session = Depends(get_db),
):
    q = db.query(Area).options(joinedload(Area.source))
    if level:
        q = q.filter(Area.level == level)
    area_ids = _region_area_ids(db, region)
    if area_ids is not None:
        q = q.filter(Area.id.in_(area_ids)) if area_ids else q.filter(Area.id == -1)
    areas = q.order_by(Area.level, Area.name).all()
    return [
        {
            "id": a.id,
            "name": a.name,
            "level": a.level,
            "parent_id": a.parent_id,
            "population": a.population,
            "population_year": a.population_year,
            "geometry": json.loads(a.geometry) if a.geometry else None,
            "source_title": a.source.title,
            "data_type": a.source.data_type,
        }
        for a in areas
    ]


# --- Waterbodies (FR-08 to FR-14) ---
@router.get("/waterbodies", tags=["GIS"])
def list_waterbodies(
    wb_type: Optional[str] = Query(default=None, alias="type"),
    search: Optional[str] = None,
    region: Optional[str] = None,
    format: str = Query(default="json", pattern="^(json|geojson)$"),
    db: Session = Depends(get_db),
):
    q = (
        db.query(Waterbody)
        .join(DataSource, Waterbody.source_id == DataSource.id)
        .options(joinedload(Waterbody.source), joinedload(Waterbody.area))
        .filter(DataSource.is_withdrawn.is_(False))
    )
    area_ids = _region_area_ids(db, region)
    if area_ids is not None:
        q = q.filter(Waterbody.area_id.in_(area_ids)) if area_ids else q.filter(Waterbody.id == -1)
    if wb_type:
        q = q.filter(Waterbody.type == wb_type.lower())
    if search:
        q = q.filter(Waterbody.name.ilike(f"%{search.strip()}%"))
    items = q.order_by(Waterbody.name).all()

    if format == "geojson":
        features = []
        for wb in items:
            features.append(
                {
                    "type": "Feature",
                    "id": wb.id,
                    "geometry": json.loads(wb.geometry),
                    "properties": {
                        "id": wb.id,
                        "source_feature_id": wb.source_feature_id,
                        "name": wb.name or "Unnamed",
                        "type": wb.type,
                        "area_ha": wb.area_ha,
                        "area_name": wb.area.name if wb.area else None,
                        "observed_on": wb.observed_on.isoformat() if wb.observed_on else None,
                        "source_title": wb.source.title,
                        "source_url": wb.source.url,
                        "data_type": wb.source.data_type,
                    },
                }
            )
        return {"type": "FeatureCollection", "features": features}

    return [
        {
            "id": wb.id,
            "source_feature_id": wb.source_feature_id,
            "name": wb.name or "Unnamed",
            "type": wb.type,
            "area_ha": wb.area_ha,
            "area_name": wb.area.name if wb.area else None,
            "observed_on": wb.observed_on.isoformat() if wb.observed_on else None,
            "geometry": json.loads(wb.geometry),
            "source_title": wb.source.title,
            "source_url": wb.source.url,
            "data_type": wb.source.data_type,
        }
        for wb in items
    ]


@router.get("/waterbodies/{waterbody_id}", tags=["GIS"])
def get_waterbody(waterbody_id: int, db: Session = Depends(get_db)):
    wb = (
        db.query(Waterbody)
        .options(joinedload(Waterbody.source), joinedload(Waterbody.area))
        .filter(Waterbody.id == waterbody_id)
        .first()
    )
    if not wb:
        raise HTTPException(status_code=404, detail="Waterbody not found.")
    return {
        "id": wb.id,
        "source_feature_id": wb.source_feature_id,
        "name": wb.name or "Unnamed",
        "type": wb.type,
        "area_ha": wb.area_ha,
        "area_name": wb.area.name if wb.area else None,
        "observed_on": wb.observed_on.isoformat() if wb.observed_on else None,
        "geometry": json.loads(wb.geometry),
        "source_title": wb.source.title,
        "source_url": wb.source.url,
        "licence": wb.source.licence,
        "data_type": wb.source.data_type,
    }


@router.get("/waterbodies/{waterbody_id}/extent", tags=["Satellite"])
def get_waterbody_extent(waterbody_id: int, db: Session = Depends(get_db)):
    wb = db.query(Waterbody).filter(Waterbody.id == waterbody_id).first()
    if not wb:
        raise HTTPException(status_code=404, detail="Waterbody not found.")
    obs = (
        db.query(SatelliteObservation)
        .options(joinedload(SatelliteObservation.source))
        .filter(SatelliteObservation.waterbody_id == waterbody_id)
        .order_by(SatelliteObservation.acquired_on.asc())
        .all()
    )
    clear_obs = [o for o in obs if o.quality_flag == "clear" and o.water_area_ha is not None]
    comparison = None
    if len(clear_obs) >= 2:
        first, last = clear_obs[0], clear_obs[-1]
        diff = round(last.water_area_ha - first.water_area_ha, 2)
        pct = round((diff / first.water_area_ha) * 100.0, 2) if first.water_area_ha > 0 else None
        comparison = {
            "from_date": first.acquired_on.isoformat(),
            "to_date": last.acquired_on.isoformat(),
            "from_area_ha": first.water_area_ha,
            "to_area_ha": last.water_area_ha,
            "change_ha": diff,
            "change_pct": pct,
            "excluded_cloud_count": sum(1 for o in obs if o.quality_flag != "clear"),
        }

    return {
        "waterbody_id": wb.id,
        "waterbody_name": wb.name,
        "disclaimer": (
            "Results are satellite-based estimates of surface water area (ha), "
            "NOT water volume. Cloud-affected scenes are flagged and excluded from change totals."
        ),
        "comparison": comparison,
        "observations": [
            {
                "id": o.id,
                "acquired_on": o.acquired_on.isoformat(),
                "sensor": o.sensor,
                "resolution_m": o.resolution_m,
                "cloud_percent": o.cloud_percent,
                "water_area_ha": o.water_area_ha,
                "method": o.method,
                "quality_flag": o.quality_flag,
                "warning": (
                    "Cloud-affected scene: excluded from automated comparison."
                    if o.quality_flag != "clear"
                    else None
                ),
                "notes": o.notes,
                "source_title": o.source.title,
                "data_type": o.source.data_type,
            }
            for o in obs
        ],
    }


# --- Stations, Rainfall, Groundwater (FR-31 to FR-36) ---
@router.get("/stations", tags=["Monitoring"])
def list_stations(
    station_type: Optional[str] = None,
    region: Optional[str] = None,
    db: Session = Depends(get_db),
):
    q = (
        db.query(Station)
        .join(DataSource, Station.source_id == DataSource.id)
        .options(joinedload(Station.source), joinedload(Station.area))
        .filter(DataSource.is_withdrawn.is_(False))
    )
    area_ids = _region_area_ids(db, region)
    if area_ids is not None:
        q = q.filter(Station.area_id.in_(area_ids)) if area_ids else q.filter(Station.id == -1)
    if station_type:
        q = q.filter(Station.station_type == station_type.lower())
    stations = q.order_by(Station.station_type, Station.name).all()
    return [
        {
            "id": s.id,
            "code": s.code,
            "name": s.name,
            "station_type": s.station_type,
            "latitude": s.latitude,
            "longitude": s.longitude,
            "area_name": s.area.name if s.area else None,
            "source_title": s.source.title,
            "data_type": s.source.data_type,
        }
        for s in stations
    ]


@router.get("/rainfall", tags=["Monitoring"])
def get_rainfall(
    station_id: Optional[int] = None,
    region: Optional[str] = None,
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
    db: Session = Depends(get_db),
):
    q = (
        db.query(RainfallObservation)
        .join(DataSource, RainfallObservation.source_id == DataSource.id)
        .join(Station, RainfallObservation.station_id == Station.id)
        .options(joinedload(RainfallObservation.station), joinedload(RainfallObservation.source))
        .filter(DataSource.is_withdrawn.is_(False))
    )
    area_ids = _region_area_ids(db, region)
    if area_ids is not None:
        q = q.filter(Station.area_id.in_(area_ids)) if area_ids else q.filter(RainfallObservation.id == -1)
    if station_id is not None:
        q = q.filter(RainfallObservation.station_id == station_id)
    if date_from is not None:
        q = q.filter(RainfallObservation.observed_on >= date_from)
    if date_to is not None:
        q = q.filter(RainfallObservation.observed_on <= date_to)
    rows = q.order_by(RainfallObservation.observed_on.asc()).all()

    total_actual = sum(r.rainfall_mm for r in rows if r.rainfall_mm is not None)
    paired_norms = [r.normal_mm for r in rows if r.rainfall_mm is not None and r.normal_mm is not None]
    paired_actuals = [r.rainfall_mm for r in rows if r.rainfall_mm is not None and r.normal_mm is not None]
    departure = None
    if paired_norms and sum(paired_norms) > 0:
        departure = calculate_meteorological_indicator(sum(paired_actuals), sum(paired_norms))

    return {
        "count": len(rows),
        "missing_count": sum(1 for r in rows if r.rainfall_mm is None),
        "total_observed_mm": round(total_actual, 2),
        "departure": departure,
        "observations": [
            {
                "id": r.id,
                "station_id": r.station_id,
                "station_name": r.station.name,
                "observed_on": r.observed_on.isoformat(),
                "rainfall_mm": r.rainfall_mm,  # null stays null (FR-33)
                "normal_mm": r.normal_mm,
                "unit": r.unit,
                "source_title": r.source.title,
                "data_type": r.source.data_type,
            }
            for r in rows
        ],
    }


@router.get("/groundwater", tags=["Monitoring"])
def get_groundwater(
    station_id: Optional[int] = None,
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
    db: Session = Depends(get_db),
):
    q = (
        db.query(GroundwaterObservation)
        .join(DataSource, GroundwaterObservation.source_id == DataSource.id)
        .options(joinedload(GroundwaterObservation.station), joinedload(GroundwaterObservation.source))
        .filter(DataSource.is_withdrawn.is_(False))
    )
    if station_id is not None:
        q = q.filter(GroundwaterObservation.station_id == station_id)
    if date_from is not None:
        q = q.filter(GroundwaterObservation.observed_on >= date_from)
    if date_to is not None:
        q = q.filter(GroundwaterObservation.observed_on <= date_to)
    rows = q.order_by(GroundwaterObservation.observed_on.asc()).all()

    trend = None
    if station_id is not None:
        trend = evaluate_groundwater_trend([(r.observed_on, r.depth_mbgl) for r in rows], min_years=5)

    return {
        "count": len(rows),
        "missing_count": sum(1 for r in rows if r.depth_mbgl is None),
        "unit": "mbgl",
        "direction_note": "Groundwater depth is in metres below ground level (larger number = lower water table).",
        "trend": trend,
        "observations": [
            {
                "id": r.id,
                "station_id": r.station_id,
                "station_name": r.station.name,
                "observed_on": r.observed_on.isoformat(),
                "depth_mbgl": r.depth_mbgl,
                "unit": r.unit,
                "source_title": r.source.title,
                "data_type": r.source.data_type,
            }
            for r in rows
        ],
    }


# --- Community Shortage Reporting (FR-22 to FR-30, BR-02, BR-07) ---
@router.post("/reports", response_model=ReportCreateResponse, status_code=status.HTTP_201_CREATED, tags=["Reports"])
def submit_report(payload: ReportCreate, request: Request, db: Session = Depends(get_db)):
    report_rate_limiter.check(f"report:{get_client_ip(request)}")
    code = generate_tracking_code()
    code_hash = hash_tracking_code(code)
    report = ShortageReport(
        area_text=payload.area_text,
        category=payload.category,
        description=payload.description,
        shortage_date=payload.shortage_date,
        latitude=payload.latitude,
        longitude=payload.longitude,
        contact_info=payload.contact_info.strip() if payload.contact_info else None,
        status="pending",  # FR-25: every new report starts as pending
        tracking_hash=code_hash,
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    return ReportCreateResponse(
        id=report.id,
        tracking_code=code,
        status="pending",
        message="Report submitted for administrator verification. Save your tracking code to check status.",
    )


@router.post("/reports/track", response_model=ReportTrackResponse, tags=["Reports"])
def track_report(payload: ReportTrackRequest, db: Session = Depends(get_db)):
    code_hash = hash_tracking_code(payload.tracking_code)
    report = (
        db.query(ShortageReport)
        .options(joinedload(ShortageReport.reviews))
        .filter(ShortageReport.tracking_hash == code_hash)
        .first()
    )
    if not report:
        raise HTTPException(status_code=404, detail="No report found for that tracking code.")
    latest_note = report.reviews[0].note if report.reviews else None
    return ReportTrackResponse(
        status=report.status,
        area_text=report.area_text,
        category=report.category,
        shortage_date=report.shortage_date,
        submitted_at=report.created_at,
        latest_note=latest_note,
    )


@router.get("/reports", response_model=List[PublicReportOut], tags=["Reports"])
def list_public_reports(
    region: Optional[str] = None,
    db: Session = Depends(get_db),
):
    """Publicly list VERIFIED reports ONLY (FR-28, BR-02, BR-07)."""
    q = db.query(ShortageReport).filter(ShortageReport.status == "verified")
    area_ids = _region_area_ids(db, region)
    if area_ids is not None:
        slug = (region or "").lower().strip()
        q = q.filter(
            (ShortageReport.area_id.in_(area_ids)) | (ShortageReport.area_text.ilike(f"%{slug}%"))
        )
    reports = q.order_by(ShortageReport.shortage_date.desc(), ShortageReport.id.desc()).all()
    return [
        PublicReportOut(
            id=r.id,
            area_text=r.area_text,
            category=r.category,
            description=r.description,
            shortage_date=r.shortage_date,
            status=r.status,
            approx_latitude=_approx_coord(r.latitude),
            approx_longitude=_approx_coord(r.longitude),
            created_at=r.created_at,
        )
        for r in reports
    ]


# --- Admin Reports & Imports ---
@router.get("/admin/reports", response_model=List[AdminReportOut], tags=["Admin"])
def admin_list_reports(
    report_status: Optional[str] = Query(default=None, alias="status"),
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    q = db.query(ShortageReport).options(joinedload(ShortageReport.reviews).joinedload(ReportReview.reviewer))
    if report_status:
        q = q.filter(ShortageReport.status == report_status.lower())
    reports = q.order_by(ShortageReport.created_at.desc()).all()
    return [
        AdminReportOut(
            id=r.id,
            area_text=r.area_text,
            category=r.category,
            description=r.description,
            shortage_date=r.shortage_date,
            status=r.status,
            latitude=r.latitude,
            longitude=r.longitude,
            contact_info=r.contact_info,
            created_at=r.created_at,
            reviews=[
                {
                    "id": rev.id,
                    "decision": rev.decision,
                    "note": rev.note,
                    "reviewer": rev.reviewer.username if rev.reviewer else "unknown",
                    "reviewed_at": rev.reviewed_at.isoformat(),
                }
                for rev in r.reviews
            ],
        )
        for r in reports
    ]


@router.patch("/admin/reports/{report_id}", tags=["Admin"])
def admin_review_report(
    report_id: int,
    payload: ReportReviewUpdate,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    report = db.query(ShortageReport).filter(ShortageReport.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found.")
    old_status = report.status
    report.status = payload.status
    review = ReportReview(
        report_id=report.id,
        reviewer_id=admin.id,
        decision=payload.status,
        note=payload.note.strip(),
    )
    db.add(review)
    log_audit(
        db,
        admin,
        f"report_{payload.status}",
        "shortage_reports",
        str(report.id),
        details=f"Changed status {old_status} -> {payload.status}. Note: {payload.note.strip()}",
    )
    db.commit()
    return {"id": report.id, "status": report.status, "note": payload.note.strip()}


@router.post("/admin/imports", tags=["Admin"])
async def admin_import_dataset(
    dataset_kind: str = Form(...),
    title: str = Form(...),
    publisher: str = Form(...),
    url: str = Form(""),
    licence: str = Form(...),
    data_type: str = Form("sample"),
    spatial_coverage: str = Form("Villupuram District"),
    notes: str = Form(""),
    file: UploadFile = File(...),
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    if data_type not in ("actual", "sample", "simulated"):
        raise HTTPException(status_code=422, detail="data_type must be actual, sample, or simulated.")
    content = await file.read()
    if len(content) > settings.max_upload_bytes:
        raise HTTPException(status_code=413, detail="File exceeds 10 MB upload limit.")
    if not content:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    source = DataSource(
        title=title.strip(),
        publisher=publisher.strip(),
        url=url.strip() or None,
        licence=licence.strip(),
        downloaded_on=date.today(),
        data_type=data_type,
        spatial_coverage=spatial_coverage.strip() or None,
        crs="EPSG:4326",
        notes=notes.strip() or None,
    )
    imported_count, errors = run_import(db, dataset_kind.strip().lower(), content, source)
    if errors:
        db.rollback()
        return {
            "ok": False,
            "imported_count": 0,
            "message": "Import rejected. No existing data was changed.",
            "errors": errors,
        }

    log_audit(
        db,
        admin,
        "dataset_import",
        "data_sources",
        str(source.id),
        details=f"Imported {imported_count} {dataset_kind} record(s) from {file.filename}.",
    )
    db.commit()
    return {
        "ok": True,
        "source_id": source.id,
        "imported_count": imported_count,
        "data_type": source.data_type,
        "message": f"Successfully imported {imported_count} record(s).",
    }


@router.get("/admin/audit-logs", tags=["Admin"])
def admin_audit_logs(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    logs = (
        db.query(AuditLog)
        .options(joinedload(AuditLog.user))
        .order_by(AuditLog.created_at.desc())
        .limit(100)
        .all()
    )
    return [
        {
            "id": l.id,
            "user": l.user.username if l.user else "system",
            "action": l.action,
            "entity": l.entity,
            "entity_id": l.entity_id,
            "details": l.details,
            "created_at": l.created_at.isoformat(),
        }
        for l in logs
    ]


# --- Source Register (FR-19, FR-20) ---
@router.get("/sources", response_model=List[DataSourceOut], tags=["Sources"])
def list_sources(db: Session = Depends(get_db)):
    return db.query(DataSource).order_by(DataSource.created_at.desc(), DataSource.id.desc()).all()


# --- Drought Indicators (FR-42 to FR-45) ---
@router.post("/drought/calculate", tags=["Drought"])
def calculate_drought(
    payload: DroughtCalculateRequest,
    user: User = Depends(require_analyst_or_admin),
    db: Session = Depends(get_db),
):
    met = calculate_meteorological_indicator(payload.actual_rainfall_mm, payload.normal_rainfall_mm)
    agr = calculate_agricultural_indicator(payload.ndvi_current, payload.ndvi_baseline)
    hyd = calculate_hydrological_indicator(
        payload.water_area_current_ha,
        payload.water_area_baseline_ha,
        payload.groundwater_depth_current_mbgl,
        payload.groundwater_depth_baseline_mbgl,
    )

    if payload.save_result:
        for res in (met, agr, hyd):
            db.add(
                DroughtResult(
                    area_label=payload.area_label,
                    type=res["type"],
                    period_start=payload.period_start,
                    period_end=payload.period_end,
                    value=res["value"],
                    category=res["category"],
                    method_version="srs-1.0",
                    inputs_json=json.dumps(res["inputs"]),
                    created_by=user.id,
                )
            )
        log_audit(
            db,
            user,
            "drought_calculate",
            "drought_results",
            payload.area_label,
            details=f"Calculated indicators for {payload.period_start} to {payload.period_end}.",
        )
        db.commit()

    return {
        "area_label": payload.area_label,
        "period_start": payload.period_start.isoformat(),
        "period_end": payload.period_end.isoformat(),
        "disclaimer": (
            "These three drought indicators are evaluated separately for decision support. "
            "They are NOT forecasts or official drought declarations."
        ),
        "indicators": {
            "meteorological": met,
            "agricultural": agr,
            "hydrological": hyd,
        },
    }


@router.get("/drought/results", tags=["Drought"])
def list_drought_results(db: Session = Depends(get_db)):
    rows = db.query(DroughtResult).order_by(DroughtResult.created_at.desc()).limit(30).all()
    return [
        {
            "id": r.id,
            "area_label": r.area_label,
            "type": r.type,
            "period_start": r.period_start.isoformat(),
            "period_end": r.period_end.isoformat(),
            "value": r.value,
            "category": r.category,
            "method_version": r.method_version,
            "inputs": json.loads(r.inputs_json),
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]


# --- Fair Distribution Decision Support (FR-46 to FR-51) ---
@router.post("/allocations", status_code=status.HTTP_201_CREATED, tags=["Allocations"])
def create_allocation_scenario(
    payload: AllocationCreateRequest,
    user: User = Depends(require_analyst_or_admin),
    db: Session = Depends(get_db),
):
    result = calculate_fair_allocation(
        available_supply_litres=payload.available_supply_litres,
        losses_litres=payload.losses_litres,
        lpcd=payload.lpcd,
        days=payload.days,
        areas=[a.model_dump() for a in payload.areas],
    )
    scenario = AllocationScenario(
        title=payload.title.strip(),
        created_by=user.id,
        supply=payload.available_supply_litres,
        losses=payload.losses_litres,
        unit="litres",
        inputs_json=json.dumps(payload.model_dump()),
        result_json=json.dumps(result),
        status="pending_review",
    )
    db.add(scenario)
    db.flush()
    log_audit(
        db,
        user,
        "allocation_created",
        "allocation_scenarios",
        str(scenario.id),
        details=f"Created scenario '{scenario.title}' awaiting human review.",
    )
    db.commit()
    db.refresh(scenario)
    return {
        "id": scenario.id,
        "title": scenario.title,
        "status": scenario.status,
        "result": result,
        "advisory_notice": (
            "Advisory suggestion only — requires human review before any action. "
            "AquaShare never sends commands to physical water infrastructure."
        ),
        "created_at": scenario.created_at.isoformat(),
    }


@router.get("/allocations", tags=["Allocations"])
def list_allocations(db: Session = Depends(get_db)):
    rows = db.query(AllocationScenario).order_by(AllocationScenario.created_at.desc()).limit(25).all()
    return [
        {
            "id": s.id,
            "title": s.title,
            "supply": s.supply,
            "losses": s.losses,
            "status": s.status,
            "review_note": s.review_note,
            "result": json.loads(s.result_json),
            "created_at": s.created_at.isoformat(),
            "reviewed_at": s.reviewed_at.isoformat() if s.reviewed_at else None,
        }
        for s in rows
    ]


@router.patch("/allocations/{scenario_id}/review", tags=["Allocations"])
def review_allocation_scenario(
    scenario_id: int,
    payload: AllocationReviewRequest,
    user: User = Depends(require_analyst_or_admin),
    db: Session = Depends(get_db),
):
    scenario = db.query(AllocationScenario).filter(AllocationScenario.id == scenario_id).first()
    if not scenario:
        raise HTTPException(status_code=404, detail="Allocation scenario not found.")
    scenario.status = payload.decision
    scenario.review_note = payload.review_note.strip()
    scenario.reviewed_by = user.id
    scenario.reviewed_at = datetime.now(timezone.utc)
    log_audit(
        db,
        user,
        f"allocation_{payload.decision}",
        "allocation_scenarios",
        str(scenario.id),
        details=f"Human review decision: {payload.decision}. Reason: {payload.review_note.strip()}",
    )
    db.commit()
    return {
        "id": scenario.id,
        "status": scenario.status,
        "review_note": scenario.review_note,
        "reviewed_at": scenario.reviewed_at.isoformat(),
    }
