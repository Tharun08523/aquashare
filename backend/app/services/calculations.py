"""Pure business-logic calculations per SRS Section 9.

Kept separate from API routes so every rule and formula can be unit-tested directly.
"""

from datetime import date
from typing import Any, Dict, List, Optional, Tuple


# --- 9.2 Meteorological Drought / IMD Rainfall Departure ---
def classify_imd_departure(departure_pct: float) -> str:
    """Classify rainfall percentage departure using the commonly published IMD scheme."""
    if departure_pct <= -100.0:
        return "No rain"
    if departure_pct <= -60.0:
        return "Large deficient"
    if departure_pct <= -20.0:
        return "Deficient"
    if departure_pct <= 19.0:
        return "Normal"
    if departure_pct <= 59.0:
        return "Excess"
    return "Large excess"


def calculate_meteorological_indicator(
    actual_rainfall_mm: Optional[float],
    normal_rainfall_mm: Optional[float],
) -> Dict[str, Any]:
    formula = "Departure (%) = (Actual rainfall − Normal rainfall) ÷ Normal rainfall × 100"
    disclaimer = (
        "Indicator only — not a forecast or official drought declaration. "
        "A rainfall deficit alone does not prove a drought."
    )
    if actual_rainfall_mm is None or normal_rainfall_mm is None or normal_rainfall_mm <= 0:
        return {
            "type": "meteorological",
            "status": "insufficient_data",
            "value": None,
            "unit": "% departure",
            "category": "Insufficient data",
            "formula": formula,
            "inputs": {
                "actual_rainfall_mm": actual_rainfall_mm,
                "normal_rainfall_mm": normal_rainfall_mm,
            },
            "thresholds": {
                "Large excess": "+60% or more",
                "Excess": "+20% to +59%",
                "Normal": "−19% to +19%",
                "Deficient": "−59% to −20%",
                "Large deficient": "−99% to −60%",
                "No rain": "−100%",
            },
            "uncertainty": "Missing actual rainfall or long-period normal value.",
            "disclaimer": disclaimer,
        }

    departure = round(((actual_rainfall_mm - normal_rainfall_mm) / normal_rainfall_mm) * 100.0, 2)
    category = classify_imd_departure(departure)
    return {
        "type": "meteorological",
        "status": "calculated",
        "value": departure,
        "unit": "% departure",
        "category": category,
        "formula": formula,
        "inputs": {
            "actual_rainfall_mm": actual_rainfall_mm,
            "normal_rainfall_mm": normal_rainfall_mm,
        },
        "thresholds": {
            "Large excess": "+60% or more",
            "Excess": "+20% to +59%",
            "Normal": "−19% to +19%",
            "Deficient": "−59% to −20%",
            "Large deficient": "−99% to −60%",
            "No rain": "−100%",
        },
        "uncertainty": (
            "Station-level departure depends on gauge density and baseline period; "
            "confirm thresholds against current IMD glossary before release."
        ),
        "disclaimer": disclaimer,
    }


def calculate_agricultural_indicator(
    ndvi_current: Optional[float],
    ndvi_baseline: Optional[float],
) -> Dict[str, Any]:
    formula = "NDVI Anomaly = Current NDVI − Multi-year Baseline NDVI (rough vegetation proxy)"
    disclaimer = (
        "Indicator only — not a forecast or official drought declaration. "
        "NDVI is a rough proxy for vegetation stress and can be affected by cropping shifts or clouds."
    )
    if ndvi_current is None or ndvi_baseline is None:
        return {
            "type": "agricultural",
            "status": "insufficient_data",
            "value": None,
            "unit": "NDVI diff",
            "category": "Insufficient data",
            "formula": formula,
            "inputs": {"ndvi_current": ndvi_current, "ndvi_baseline": ndvi_baseline},
            "thresholds": {
                "Normal or favorable": "≥ −0.05",
                "Watch / mild stress": "−0.05 to −0.14",
                "Elevated stress": "< −0.15",
            },
            "uncertainty": "Requires multi-year NDVI and crop season context.",
            "disclaimer": disclaimer,
        }

    anomaly = round(ndvi_current - ndvi_baseline, 3)
    if anomaly < -0.15:
        category = "Elevated vegetation stress"
    elif anomaly < -0.05:
        category = "Mild vegetation stress (Watch)"
    else:
        category = "Normal or favorable"
    return {
        "type": "agricultural",
        "status": "calculated",
        "value": anomaly,
        "unit": "NDVI diff",
        "category": category,
        "formula": formula,
        "inputs": {"ndvi_current": ndvi_current, "ndvi_baseline": ndvi_baseline},
        "thresholds": {
            "Normal or favorable": "≥ −0.05",
            "Watch / mild stress": "−0.05 to −0.14",
            "Elevated stress": "< −0.15",
        },
        "uncertainty": (
            "NDVI does not directly measure soil moisture; verify against local crop records "
            "and rainfall history."
        ),
        "disclaimer": disclaimer,
    }


def calculate_hydrological_indicator(
    water_area_current_ha: Optional[float],
    water_area_baseline_ha: Optional[float],
    groundwater_depth_current_mbgl: Optional[float],
    groundwater_depth_baseline_mbgl: Optional[float],
) -> Dict[str, Any]:
    formula = (
        "Surface water change (%) = (Current area − Baseline area) ÷ Baseline area × 100; "
        "Groundwater change (m) = Current depth − Baseline depth (positive = LOWER water table)."
    )
    disclaimer = (
        "Indicator only — not a forecast or official drought declaration. "
        "Satellite estimates reflect surface water area, NOT water volume."
    )

    has_surface = water_area_current_ha is not None and water_area_baseline_ha is not None and water_area_baseline_ha > 0
    has_gw = groundwater_depth_current_mbgl is not None and groundwater_depth_baseline_mbgl is not None

    if not has_surface and not has_gw:
        return {
            "type": "hydrological",
            "status": "insufficient_data",
            "value": None,
            "unit": "% / mbgl",
            "category": "Insufficient data",
            "formula": formula,
            "inputs": {
                "water_area_current_ha": water_area_current_ha,
                "water_area_baseline_ha": water_area_baseline_ha,
                "groundwater_depth_current_mbgl": groundwater_depth_current_mbgl,
                "groundwater_depth_baseline_mbgl": groundwater_depth_baseline_mbgl,
            },
            "thresholds": {
                "Normal": "Surface ≥ −15% and GW drop < 1.0 m",
                "Watch": "Surface −15% to −39% or GW drop 1.0–2.0 m",
                "Severe": "Surface ≤ −40% or GW drop > 2.0 m",
            },
            "uncertainty": "Requires dated surface-water imagery and/or groundwater station baseline.",
            "disclaimer": disclaimer,
        }

    surface_pct: Optional[float] = None
    gw_drop_m: Optional[float] = None
    if has_surface:
        surface_pct = round(
            ((water_area_current_ha - water_area_baseline_ha) / water_area_baseline_ha) * 100.0,
            2,
        )
    if has_gw:
        # Larger mbgl = deeper/lower water table
        gw_drop_m = round(groundwater_depth_current_mbgl - groundwater_depth_baseline_mbgl, 2)

    severity = 0
    if surface_pct is not None:
        if surface_pct <= -40:
            severity = max(severity, 2)
        elif surface_pct <= -15:
            severity = max(severity, 1)
    if gw_drop_m is not None:
        if gw_drop_m > 2.0:
            severity = max(severity, 2)
        elif gw_drop_m >= 1.0:
            severity = max(severity, 1)

    category = ["Normal", "Watch (Moderate decline)", "Severe decline"][severity]
    primary_val = surface_pct if surface_pct is not None else gw_drop_m
    primary_unit = "% surface area change" if surface_pct is not None else "m groundwater depth change (+ = lower)"

    return {
        "type": "hydrological",
        "status": "calculated",
        "value": primary_val,
        "unit": primary_unit,
        "surface_area_change_pct": surface_pct,
        "groundwater_depth_change_m": gw_drop_m,
        "category": category,
        "formula": formula,
        "inputs": {
            "water_area_current_ha": water_area_current_ha,
            "water_area_baseline_ha": water_area_baseline_ha,
            "groundwater_depth_current_mbgl": groundwater_depth_current_mbgl,
            "groundwater_depth_baseline_mbgl": groundwater_depth_baseline_mbgl,
        },
        "thresholds": {
            "Normal": "Surface ≥ −15% and GW drop < 1.0 m",
            "Watch": "Surface −15% to −39% or GW drop 1.0–2.0 m",
            "Severe": "Surface ≤ −40% or GW drop > 2.0 m",
        },
        "uncertainty": (
            "Surface area is sensitive to cloud, shadow, vegetation, and mixed edge pixels. "
            "Groundwater depth is measured in metres below ground level (larger number = lower table)."
        ),
        "disclaimer": disclaimer,
    }


# --- BR-04: Groundwater trend check (same-season >= 5 years) ---
def _season_for_month(month: int) -> str:
    if month in (1, 2):
        return "winter"
    if month in (3, 4, 5):
        return "pre_monsoon"
    if month in (6, 7, 8, 9):
        return "sw_monsoon"
    return "ne_monsoon"


def evaluate_groundwater_trend(
    records: List[Tuple[date, Optional[float]]],
    min_years: int = 5,
) -> Dict[str, Any]:
    """Evaluate groundwater trend strictly following BR-04.

    Requires comparable same-season records for at least `min_years` distinct years
    from the same station. Larger mbgl means a LOWER water table.
    """
    by_season: Dict[str, Dict[int, List[float]]] = {}
    for obs_date, depth in records:
        if depth is None:
            continue
        season = _season_for_month(obs_date.month)
        by_season.setdefault(season, {}).setdefault(obs_date.year, []).append(depth)

    eligible: Optional[Tuple[str, List[Tuple[int, float]]]] = None
    best_years_count = 0
    best_season = None

    for season, year_map in by_season.items():
        if len(year_map) > best_years_count:
            best_years_count = len(year_map)
            best_season = season
        if len(year_map) >= min_years:
            series = sorted(
                (year, sum(vals) / len(vals)) for year, vals in year_map.items()
            )
            if eligible is None or len(series) > len(eligible[1]):
                eligible = (season, series)

    if eligible is None:
        return {
            "eligible": False,
            "trend": "insufficient_history",
            "message": (
                f"Trend not flagged: requires comparable same-season records for at least "
                f"{min_years} years from this station (BR-04). "
                f"Currently {best_years_count} year(s) available in best season ({best_season or 'none'})."
            ),
            "years_count": best_years_count,
            "season": best_season,
            "slope_m_per_year": None,
        }

    season, series = eligible
    xs = [float(year) for year, _ in series]
    ys = [val for _, val in series]
    n = len(xs)
    x_mean = sum(xs) / n
    y_mean = sum(ys) / n
    denom = sum((x - x_mean) ** 2 for x in xs)
    slope = sum((x - x_mean) * (y - y_mean) for x, y in zip(xs, ys)) / denom if denom else 0.0
    slope = round(slope, 3)

    if slope > 0.1:
        trend = "declining"
        summary = (
            f"Declining water table ({season.replace('_', ' ')}): depth increasing by "
            f"+{slope} m/year over {n} years (larger mbgl = lower water table)."
        )
    elif slope < -0.1:
        trend = "recovering"
        summary = (
            f"Recovering water table ({season.replace('_', ' ')}): depth decreasing by "
            f"{slope} m/year over {n} years (smaller mbgl = higher water table)."
        )
    else:
        trend = "stable"
        summary = (
            f"Relatively stable ({season.replace('_', ' ')}): {slope:+.3f} m/year over {n} years."
        )

    return {
        "eligible": True,
        "trend": trend,
        "message": summary,
        "years_count": n,
        "season": season,
        "slope_m_per_year": slope,
        "annual_series": [{"year": y, "avg_depth_mbgl": round(v, 2)} for y, v in series],
    }


# --- 9.4 Fair-distribution method (first version) ---
def calculate_fair_allocation(
    available_supply_litres: float,
    losses_litres: float,
    lpcd: float,
    days: int,
    areas: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """Compute explainable proportional allocation prioritizing drinking/domestic needs.

    Satisfies SRS Section 9.4:
      1. Min drinking need = population * lpcd * days (default 55 LPCD, JJM rural level)
      2. Subtract stated losses from available supply
      3. If net supply < total min need, share proportionally to min need
      4. Otherwise meet min need first, then share remainder proportionally to other demand
      5. Never allocate more than an area demands or can receive (max_capacity_litres)
      6. Return every step, shortfall, and assumption for human review
    """
    net_supply = max(0.0, available_supply_litres - losses_litres)

    items = []
    for a in areas:
        pop = int(a["population"])
        min_need = round(pop * lpcd * days, 2)
        other_demand = round(float(a.get("other_demand_litres", 0.0)), 2)
        total_demand = round(min_need + other_demand, 2)
        cap = a.get("max_capacity_litres")
        cap_val = round(float(cap), 2) if cap is not None else None
        effective_demand = min(total_demand, cap_val) if cap_val is not None else total_demand
        effective_min = min(min_need, cap_val) if cap_val is not None else min_need
        items.append(
            {
                "name": a["name"],
                "population": pop,
                "min_drinking_need_litres": min_need,
                "other_demand_litres": other_demand,
                "total_demand_litres": total_demand,
                "max_capacity_litres": cap_val,
                "effective_min_litres": effective_min,
                "effective_total_litres": effective_demand,
                "allocated_litres": 0.0,
            }
        )

    total_min_need = sum(i["effective_min_litres"] for i in items)
    total_other_demand = sum(
        max(0.0, i["effective_total_litres"] - i["effective_min_litres"]) for i in items
    )

    steps = [
        f"Available supply: {available_supply_litres:,.2f} L minus stated losses "
        f"{losses_litres:,.2f} L = net distributable supply {net_supply:,.2f} L.",
        f"Minimum drinking & domestic norm: {lpcd} L/person/day × {days} day(s) "
        f"(Jal Jeevan Mission rural reference starting value; editable).",
        f"Total capped minimum drinking need: {total_min_need:,.2f} L.",
    ]

    if net_supply <= 0 or total_min_need == 0 and total_other_demand == 0:
        steps.append("Net supply or total demand is zero; all allocations set to 0 L.")
    elif net_supply < total_min_need:
        steps.append(
            "Net supply is BELOW total minimum drinking need. Sharing proportionally "
            "to each area's minimum drinking need (deficit mode)."
        )
        # Proportional share with cap awareness (iterative water-filling safe)
        for item in items:
            share = net_supply * (item["effective_min_litres"] / total_min_need)
            item["allocated_litres"] = round(min(share, item["effective_total_litres"]), 2)
    else:
        steps.append(
            "Net supply meets total minimum drinking need. Meeting minimum drinking needs "
            "first, then sharing remainder proportionally to other unmet demand."
        )
        remaining = net_supply
        for item in items:
            item["allocated_litres"] = item["effective_min_litres"]
            remaining -= item["effective_min_litres"]

        if remaining > 0 and total_other_demand > 0:
            # Redistribute up to each area's effective_total_litres
            other_needs = {
                idx: max(0.0, item["effective_total_litres"] - item["allocated_litres"])
                for idx, item in enumerate(items)
            }
            active = {idx: need for idx, need in other_needs.items() if need > 0}
            while remaining > 1e-6 and active:
                active_total = sum(active.values())
                if remaining >= active_total:
                    for idx, need in list(active.items()):
                        items[idx]["allocated_litres"] += need
                        remaining -= need
                    active.clear()
                else:
                    for idx, need in list(active.items()):
                        items[idx]["allocated_litres"] += remaining * (need / active_total)
                    remaining = 0.0

    # Ensure rounding never exceeds net supply
    total_allocated = round(sum(i["allocated_litres"] for i in items), 2)
    if total_allocated > net_supply and items:
        excess = round(total_allocated - net_supply, 2)
        largest = max(items, key=lambda x: x["allocated_litres"])
        largest["allocated_litres"] = round(max(0.0, largest["allocated_litres"] - excess), 2)
        total_allocated = round(sum(i["allocated_litres"] for i in items), 2)

    results = []
    for item in items:
        alloc = round(item["allocated_litres"], 2)
        unmet = round(max(0.0, item["total_demand_litres"] - alloc), 2)
        unmet_min = round(max(0.0, item["min_drinking_need_litres"] - alloc), 2)
        if unmet_min > 0:
            reason = "Proportional drinking-water share (supply below total minimum need)."
        elif alloc < item["total_demand_litres"]:
            reason = "Minimum drinking need met; remaining supply shared proportionally for other demand."
        else:
            reason = "Full demand met (within capacity limit if specified)."
        results.append(
            {
                "name": item["name"],
                "population": item["population"],
                "min_drinking_need_litres": item["min_drinking_need_litres"],
                "other_demand_litres": item["other_demand_litres"],
                "total_demand_litres": item["total_demand_litres"],
                "max_capacity_litres": item["max_capacity_litres"],
                "recommended_allocation_litres": alloc,
                "unmet_demand_litres": unmet,
                "unmet_drinking_need_litres": unmet_min,
                "reason": reason,
            }
        )

    total_demand_all = round(sum(i["total_demand_litres"] for i in items), 2)
    total_unmet_all = round(sum(r["unmet_demand_litres"] for r in results), 2)

    return {
        "available_supply_litres": round(available_supply_litres, 2),
        "losses_litres": round(losses_litres, 2),
        "net_distributable_litres": round(net_supply, 2),
        "lpcd_norm": lpcd,
        "days": days,
        "total_min_drinking_need_litres": round(total_min_need, 2),
        "total_demand_litres": total_demand_all,
        "total_allocated_litres": total_allocated,
        "total_unmet_demand_litres": total_unmet_all,
        "surplus_litres": round(max(0.0, net_supply - total_allocated), 2),
        "allocations": results,
        "steps": steps,
        "limitations": (
            "Proportional sharing is one definition of fairness. Human reviewers must account "
            "for vulnerable households, existing rights, water quality, and local rules that "
            "this formula does not know. Suggestions never control physical infrastructure."
        ),
    }
