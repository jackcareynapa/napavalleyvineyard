"""
Build a GeoJSON FeatureCollection from geocoded winery profiles.

Input:  .tmp/wineries-geocoded.json
Output: web/data/wineries.geojson
"""

import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
INPUT_FILE = PROJECT_ROOT / ".tmp" / "wineries-geocoded.json"
OUTPUT_FILE = PROJECT_ROOT / "web" / "data" / "wineries.geojson"


def build_feature(winery: dict) -> dict:
    lat = winery.get("latitude")
    lng = winery.get("longitude")
    if not lat or not lng:
        return None

    props = {
        "name": winery.get("name"),
        "slug": winery.get("slug"),
        "description": winery.get("description"),
        "address": winery.get("address"),
        "city": winery.get("city"),
        "appellation": winery.get("appellation"),
        "varietals": winery.get("varietals"),
        "hours": winery.get("hours"),
        "appointment_only": winery.get("appointment_only"),
        "phone": winery.get("phone"),
        "website": winery.get("website"),
        "social_media": winery.get("social_media"),
        "image_url": winery.get("image_url"),
        "napa_green": winery.get("napa_green"),
        "features": winery.get("features"),
        "min_tasting_price": winery.get("min_tasting_price"),
        "geocode_quality": winery.get("geocode_quality"),
        "source_url": winery.get("source_url"),
    }

    return {
        "type": "Feature",
        "geometry": {
            "type": "Point",
            "coordinates": [lng, lat],
        },
        "properties": {k: v for k, v in props.items() if v is not None},
    }


def main():
    with open(INPUT_FILE) as f:
        wineries = json.load(f)

    features = []
    for w in wineries:
        feat = build_feature(w)
        if feat:
            features.append(feat)

    geojson = {
        "type": "FeatureCollection",
        "features": features,
    }

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_FILE, "w") as f:
        json.dump(geojson, f, indent=2)

    quality_counts = {}
    for f_item in features:
        q = f_item["properties"].get("geocode_quality", "unknown")
        quality_counts[q] = quality_counts.get(q, 0) + 1

    print(f"Built GeoJSON with {len(features)} wineries")
    print(f"Geocode quality: {quality_counts}")
    print(f"Output: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
