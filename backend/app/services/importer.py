"""Atomic CSV & GeoJSON dataset importer with strict row validation (FR-15 to FR-20, NFR-13).

If ANY row or feature is invalid, NO data is persisted to the database and a detailed
error summary is returned.
"""

import csv
import io
import json
from datetime import date
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy.orm import Session

from app.models.entities import (
    DataSource,
    GroundwaterObservation,
    RainfallObservation,
    Station,
    Waterbody,
)


def _parse_date(val: str, field_name: str) -> date:
    try:
        return date.fromisoformat(val.strip())
    except (ValueError, AttributeError):
        raise ValueError(f"{field_name} must be in YYYY-MM-DD format (got {val!r}).")


def _parse_optional_float(val: Any, field_name: str, min_val: Optional[float] = None) -> Optional[float]:
    if val is None or str(val).strip() == "":
        return None
    try:
        num = float(str(val).strip())
    except ValueError:
        raise ValueError(f"{field_name} must be numeric (got {val!r}).")
    if min_val is not None and num < min_val:
        raise ValueError(f"{field_name} must be >= {min_val} (got {num}).")
    return num


def _validate_and_import_rainfall_csv(
    db: Session,
    content: bytes,
    source: DataSource,
) -> Tuple[int, List[Dict[str, Any]]]:
    required_cols = {"station_code", "station_name", "latitude", "longitude", "observed_on", "rainfall_mm"}
    reader = csv.DictReader(io.StringIO(content.decode("utf-8-sig")))
    headers = set(reader.fieldnames or [])
    missing = required_cols - headers
    if missing:
        return 0, [{"row": 0, "error": f"Missing required CSV columns: {', '.join(sorted(missing))}"}]

    errors: List[Dict[str, Any]] = []
    parsed_rows = []
    seen_keys = set()

    for idx, row in enumerate(reader, start=2):
        try:
            code = (row.get("station_code") or "").strip()
            name = (row.get("station_name") or "").strip()
            if not code or not name:
                raise ValueError("station_code and station_name are required.")
            lat = _parse_optional_float(row.get("latitude"), "latitude")
            lon = _parse_optional_float(row.get("longitude"), "longitude")
            if lat is None or not (-90 <= lat <= 90):
                raise ValueError(f"latitude out of range [-90, 90]: {lat}")
            if lon is None or not (-180 <= lon <= 180):
                raise ValueError(f"longitude out of range [-180, 180]: {lon}")
            obs_date = _parse_date(row.get("observed_on") or "", "observed_on")
            rain = _parse_optional_float(row.get("rainfall_mm"), "rainfall_mm", min_val=0.0)
            normal = _parse_optional_float(row.get("normal_mm"), "normal_mm", min_val=0.0)
            dup_key = (code, obs_date)
            if dup_key in seen_keys:
                raise ValueError(f"Duplicate row in file for station {code} on {obs_date}.")
            seen_keys.add(dup_key)
            parsed_rows.append((code, name, lat, lon, obs_date, rain, normal))
        except ValueError as exc:
            errors.append({"row": idx, "error": str(exc)})

    if errors:
        return 0, errors

    db.add(source)
    db.flush()

    station_cache: Dict[str, Station] = {}
    for code, name, lat, lon, obs_date, rain, normal in parsed_rows:
        st = station_cache.get(code)
        if not st:
            st = Station(
                code=code,
                name=name,
                station_type="rainfall",
                latitude=lat,
                longitude=lon,
                source_id=source.id,
            )
            db.add(st)
            db.flush()
            station_cache[code] = st
        db.add(
            RainfallObservation(
                station_id=st.id,
                observed_on=obs_date,
                rainfall_mm=rain,
                normal_mm=normal,
                unit="mm",
                source_id=source.id,
            )
        )
    db.commit()
    return len(parsed_rows), []


def _validate_and_import_groundwater_csv(
    db: Session,
    content: bytes,
    source: DataSource,
) -> Tuple[int, List[Dict[str, Any]]]:
    required_cols = {"station_code", "station_name", "latitude", "longitude", "observed_on", "depth_mbgl"}
    reader = csv.DictReader(io.StringIO(content.decode("utf-8-sig")))
    headers = set(reader.fieldnames or [])
    missing = required_cols - headers
    if missing:
        return 0, [{"row": 0, "error": f"Missing required CSV columns: {', '.join(sorted(missing))}"}]

    errors: List[Dict[str, Any]] = []
    parsed_rows = []
    seen_keys = set()

    for idx, row in enumerate(reader, start=2):
        try:
            code = (row.get("station_code") or "").strip()
            name = (row.get("station_name") or "").strip()
            if not code or not name:
                raise ValueError("station_code and station_name are required.")
            lat = _parse_optional_float(row.get("latitude"), "latitude")
            lon = _parse_optional_float(row.get("longitude"), "longitude")
            if lat is None or not (-90 <= lat <= 90):
                raise ValueError(f"latitude out of range [-90, 90]: {lat}")
            if lon is None or not (-180 <= lon <= 180):
                raise ValueError(f"longitude out of range [-180, 180]: {lon}")
            obs_date = _parse_date(row.get("observed_on") or "", "observed_on")
            depth = _parse_optional_float(row.get("depth_mbgl"), "depth_mbgl", min_val=0.0)
            dup_key = (code, obs_date)
            if dup_key in seen_keys:
                raise ValueError(f"Duplicate row in file for station {code} on {obs_date}.")
            seen_keys.add(dup_key)
            parsed_rows.append((code, name, lat, lon, obs_date, depth))
        except ValueError as exc:
            errors.append({"row": idx, "error": str(exc)})

    if errors:
        return 0, errors

    db.add(source)
    db.flush()

    station_cache: Dict[str, Station] = {}
    for code, name, lat, lon, obs_date, depth in parsed_rows:
        st = station_cache.get(code)
        if not st:
            st = Station(
                code=code,
                name=name,
                station_type="groundwater",
                latitude=lat,
                longitude=lon,
                source_id=source.id,
            )
            db.add(st)
            db.flush()
            station_cache[code] = st
        db.add(
            GroundwaterObservation(
                station_id=st.id,
                observed_on=obs_date,
                depth_mbgl=depth,
                unit="mbgl",
                source_id=source.id,
            )
        )
    db.commit()
    return len(parsed_rows), []


def _validate_and_import_waterbodies_geojson(
    db: Session,
    content: bytes,
    source: DataSource,
) -> Tuple[int, List[Dict[str, Any]]]:
    try:
        payload = json.loads(content.decode("utf-8-sig"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        return 0, [{"row": 0, "error": f"Invalid GeoJSON file: {exc}"}]

    if payload.get("type") != "FeatureCollection" or not isinstance(payload.get("features"), list):
        return 0, [{"row": 0, "error": "GeoJSON must be a FeatureCollection with a features array."}]

    valid_geom_types = {"Point", "MultiPoint", "LineString", "Polygon", "MultiPolygon"}
    errors: List[Dict[str, Any]] = []
    parsed_features = []

    for idx, feat in enumerate(payload["features"], start=1):
        geom = feat.get("geometry")
        props = feat.get("properties") or {}
        if not isinstance(geom, dict) or geom.get("type") not in valid_geom_types or not geom.get("coordinates"):
            errors.append({"row": idx, "error": f"Invalid or missing geometry in feature {idx}."})
            continue
        raw_name = props.get("name")
        # FR-10: label a missing name as Unnamed instead of inventing one
        name = str(raw_name).strip() if raw_name and str(raw_name).strip() else "Unnamed"
        wb_type = str(props.get("type") or "tank").strip().lower()
        area_ha = None
        if props.get("area_ha") is not None and str(props.get("area_ha")).strip() != "":
            try:
                area_ha = float(props["area_ha"])
                if area_ha < 0:
                    raise ValueError("area_ha cannot be negative")
            except ValueError:
                errors.append({"row": idx, "error": f"Invalid area_ha in feature {idx}."})
                continue
        obs_date = None
        if props.get("observed_on"):
            try:
                obs_date = _parse_date(str(props["observed_on"]), "observed_on")
            except ValueError as exc:
                errors.append({"row": idx, "error": str(exc)})
                continue
        parsed_features.append(
            {
                "source_feature_id": str(props.get("source_feature_id") or feat.get("id") or f"feat-{idx}"),
                "name": name,
                "type": wb_type,
                "area_ha": area_ha,
                "geometry": json.dumps(geom),
                "observed_on": obs_date,
            }
        )

    if errors:
        return 0, errors

    db.add(source)
    db.flush()
    for pf in parsed_features:
        db.add(Waterbody(source_id=source.id, **pf))
    db.commit()
    return len(parsed_features), []


def run_import(
    db: Session,
    dataset_kind: str,
    content: bytes,
    source: DataSource,
) -> Tuple[int, List[Dict[str, Any]]]:
    if dataset_kind == "rainfall":
        return _validate_and_import_rainfall_csv(db, content, source)
    if dataset_kind == "groundwater":
        return _validate_and_import_groundwater_csv(db, content, source)
    if dataset_kind == "waterbodies":
        return _validate_and_import_waterbodies_geojson(db, content, source)
    return 0, [{"row": 0, "error": f"Unsupported dataset kind: {dataset_kind}. Expected rainfall, groundwater, or waterbodies."}]
