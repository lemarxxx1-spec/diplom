from __future__ import annotations

from services.data_loader import load_json


def load_russian_geo() -> tuple[list[str], dict[str, list[str]]]:
    data = load_json("russian_geo.json", fallback={})
    regions = sorted([str(x) for x in data.get("regions", []) if str(x).strip()])
    cities_by_region_raw = data.get("cities_by_region", {})
    cities_by_region: dict[str, list[str]] = {}
    if isinstance(cities_by_region_raw, dict):
        for region, cities in cities_by_region_raw.items():
            cities_by_region[str(region)] = sorted(
                [str(c) for c in (cities or []) if str(c).strip()]
            )
    return regions, cities_by_region

