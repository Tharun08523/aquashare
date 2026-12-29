"""Fetch REAL district boundaries and named waterbodies from OpenStreetMap (ODbL 1.0).

Stores raw/processed GeoJSON locally under data/processed/ with full provenance:
- Publisher: OpenStreetMap contributors
- Licence: Open Database License (ODbL 1.0)
- Download date: recorded in metadata
"""

import json
import math
from datetime import date
from pathlib import Path
from typing import Any, Dict, List, Tuple

import httpx

ROOT = Path(__file__).resolve().parent.parent
PROC_DIR = ROOT / "data" / "processed"
PROC_DIR.mkdir(parents=True, exist_ok=True)

HEADERS = {"User-Agent": "AquaShare-Civic-Water-Intelligence/1.0"}
OVERPASS_URL = "https://overpass-api.de/api/interpreter"
TODAY = date.today().isoformat()


def _ring_area_ha(coords: List[List[float]]) -> float:
    """Approximate polygon ring area in hectares (projected locally around mean latitude)."""
    if len(coords) < 4:
        return 0.0
    lat0 = sum(c[1] for c in coords) / len(coords)
    m_per_deg_lat = 111132.92 - 559.82 * math.cos(2 * math.radians(lat0))
    m_per_deg_lon = 111412.84 * math.cos(math.radians(lat0))
    pts = [(c[0] * m_per_deg_lon, c[1] * m_per_deg_lat) for c in coords]
    area_m2 = abs(
        sum(pts[i][0] * pts[i + 1][1] - pts[i + 1][0] * pts[i][1] for i in range(len(pts) - 1))
    ) / 2.0
    return round(area_m2 / 10000.0, 2)


def _geom_area_ha(geom: Dict[str, Any]) -> float:
    gtype = geom.get("type")
    if gtype == "Polygon":
        return _ring_area_ha(geom["coordinates"][0])
    if gtype == "MultiPolygon":
        return round(sum(_ring_area_ha(p[0]) for p in geom["coordinates"] if p), 2)
    return 0.0


def _simplify_ring(coords: List[List[float]], step: int = 1) -> List[List[float]]:
    if step <= 1 or len(coords) <= 8:
        return [[round(c[0], 5), round(c[1], 5)] for c in coords]
    out = [[round(coords[i][0], 5), round(coords[i][1], 5)] for i in range(0, len(coords), step)]
    if out[0] != out[-1]:
        out.append(out[0])
    return out


def _simplify_geom(geom: Dict[str, Any], max_pts: int = 160) -> Dict[str, Any]:
    if geom["type"] == "Polygon":
        rings = []
        for idx, ring in enumerate(geom["coordinates"]):
            step = max(1, len(ring) // max_pts) if idx == 0 else max(1, len(ring) // 60)
            rings.append(_simplify_ring(ring, step))
        return {"type": "Polygon", "coordinates": rings}
    if geom["type"] == "MultiPolygon":
        polys = []
        for poly in geom["coordinates"]:
            if not poly:
                continue
            outer = poly[0]
            step = max(1, len(outer) // max_pts)
            polys.append([_simplify_ring(outer, step)])
        return {"type": "MultiPolygon", "coordinates": polys}
    return geom


def fetch_boundary(client: httpx.Client, label: str, query: str) -> Tuple[Dict[str, Any], List[float]]:
    r = client.get(
        "https://nominatim.openstreetmap.org/search",
        params={"q": query, "format": "jsonv2", "polygon_geojson": 1, "limit": 5, "featuretype": "county"},
    )
    r.raise_for_status()
    items = r.json()
    # Pick the largest administrative polygon (or Puducherry MultiPolygon)
    best = None
    best_area = -1.0
    for it in items:
        geom = it.get("geojson", {})
        if geom.get("type") not in ("Polygon", "MultiPolygon"):
            continue
        area = _geom_area_ha(geom)
        if best is None or area > best_area:
            best = it
            best_area = area
    if not best:
        raise RuntimeError(f"No boundary polygon found for {query}")

    bbox = [float(x) for x in best["boundingbox"]]  # [south, north, west, east]
    geom_s = _simplify_geom(best["geojson"], max_pts=180)
    feature = {
        "type": "Feature",
        "properties": {
            "name": label,
            "osm_type": best.get("osm_type"),
            "osm_id": best.get("osm_id"),
            "display_name": best.get("display_name"),
            "source": "OpenStreetMap contributors (ODbL 1.0)",
            "source_url": f"https://www.openstreetmap.org/{best.get('osm_type')}/{best.get('osm_id')}",
            "downloaded_on": TODAY,
            "est_area_ha": best_area,
        },
        "geometry": geom_s,
    }
    return feature, bbox


def _classify_wb_type(tags: Dict[str, str]) -> str:
    w = (tags.get("water") or "").lower()
    name = (tags.get("name") or "").lower()
    if w in ("reservoir", "basin") or "reservoir" in name or "dam" in name:
        return "reservoir"
    if w in ("lake", "lagoon") or "lake" in name:
        return "lake"
    if w in ("pond",) or "pond" in name or "kulam" in name:
        return "pond"
    return "tank"


def fetch_waterbodies(
    client: httpx.Client,
    region_slug: str,
    bbox: List[float],
    max_features: int = 35,
) -> Dict[str, Any]:
    south, north, west, east = bbox
    # Query named natural=water ways in the district bounding box
    ql = f"""
    [out:json][timeout:35];
    (
      way["natural"="water"]["name"]({south},{west},{north},{east});
    );
    out geom;
    """
    r = client.post(OVERPASS_URL, data={"data": ql})
    r.raise_for_status()
    data = r.json()
    elements = data.get("elements", [])

    features = []
    seen_names = set()
    for el in elements:
        tags = el.get("tags") or {}
        name = (tags.get("name") or "").strip()
        if not name:
            continue
        geom_pts = el.get("geometry") or []
        if len(geom_pts) < 4:
            continue
        coords = [[round(p["lon"], 5), round(p["lat"], 5)] for p in geom_pts]
        if coords[0] != coords[-1]:
            coords.append(coords[0])
        geom = {"type": "Polygon", "coordinates": [coords]}
        area_ha = _ring_area_ha(coords)
        if area_ha < 0.5:
            continue
        key = name.lower()
        if key in seen_names:
            continue
        seen_names.add(key)
        wb_type = _classify_wb_type(tags)
        features.append(
            {
                "type": "Feature",
                "id": f"osm-way-{el['id']}",
                "properties": {
                    "source_feature_id": f"osm-way-{el['id']}",
                    "name": name,
                    "type": wb_type,
                    "area_ha": area_ha,
                    "region": region_slug,
                    "observed_on": TODAY,
                    "osm_water_tag": tags.get("water") or "water",
                    "source_url": f"https://www.openstreetmap.org/way/{el['id']}",
                },
                "geometry": geom,
            }
        )

    # Sort largest first for clean, meaningful map display
    features.sort(key=lambda f: f["properties"]["area_ha"], reverse=True)
    features = features[:max_features]

    return {
        "type": "FeatureCollection",
        "name": f"{region_slug}_waterbodies_osm",
        "metadata": {
            "source": "OpenStreetMap contributors via Overpass API",
            "licence": "ODbL 1.0 (https://opendatacommons.org/licenses/odbl/)",
            "downloaded_on": TODAY,
            "region": region_slug,
        },
        "features": features,
    }


def main() -> None:
    with httpx.Client(timeout=45.0, headers=HEADERS) as c:
        targets = [
            ("villupuram", "Villupuram District", "Viluppuram, Tamil Nadu, India", [11.65, 12.48, 79.10, 80.02]),
            ("puducherry", "Puducherry District", "Puducherry district, Puducherry, India", [11.81, 12.06, 79.67, 79.88]),
        ]
        for slug, label, query, fallback_bbox in targets:
            print(f"Fetching boundary for {label}...")
            feat, bbox = fetch_boundary(c, label, query)
            out_b = PROC_DIR / f"{slug}_boundary_osm.geojson"
            out_b.write_text(json.dumps(feat, indent=2), encoding="utf-8")
            print(f"  Saved {out_b.name} (est {feat['properties']['est_area_ha']} ha, bbox={bbox})")

            # Use tighter bbox for Puducherry since the UT spans enclaves far away (Karaikal/Mahe/Yanam)
            wb_bbox = fallback_bbox if slug == "puducherry" else bbox
            print(f"Fetching named waterbodies for {label} from Overpass API...")
            wbs = fetch_waterbodies(c, slug, wb_bbox, max_features=30)
            out_w = PROC_DIR / f"{slug}_waterbodies_osm.geojson"
            out_w.write_text(json.dumps(wbs, indent=2), encoding="utf-8")
            print(f"  Saved {out_w.name} ({len(wbs['features'])} real named waterbodies)")


if __name__ == "__main__":
    main()
