"""
Geocode winery addresses using the Mapbox Geocoding API.

Input:  .tmp/wineries-raw.json
Output: .tmp/wineries-geocoded.json
"""

import json
import os
import time
from pathlib import Path

import requests
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")

INPUT_FILE = PROJECT_ROOT / ".tmp" / "wineries-raw.json"
OUTPUT_FILE = PROJECT_ROOT / ".tmp" / "wineries-geocoded.json"
MAPBOX_TOKEN = os.getenv("MAPBOX_ACCESS_TOKEN")

NAPA_VALLEY_CENTER = {"lat": 38.5025, "lng": -122.2654}
GEOCODE_URL = "https://api.mapbox.com/geocoding/v5/mapbox.places/{query}.json"

NAPA_BBOX = "-122.6,38.1,-122.0,38.9"


def geocode_address(address: str) -> dict | None:
    """Geocode an address string, returns {lat, lng} or None."""
    params = {
        "access_token": MAPBOX_TOKEN,
        "limit": 1,
        "bbox": NAPA_BBOX,
        "types": "address,poi",
    }
    url = GEOCODE_URL.format(query=requests.utils.quote(address))
    try:
        resp = requests.get(url, params=params, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        features = data.get("features", [])
        if features:
            lng, lat = features[0]["center"]
            return {"lat": lat, "lng": lng}
    except Exception as e:
        print(f"  Geocoding error for '{address}': {e}")
    return None


def main():
    if not MAPBOX_TOKEN:
        print("ERROR: MAPBOX_ACCESS_TOKEN not set in .env")
        return

    with open(INPUT_FILE) as f:
        wineries = json.load(f)

    geocoded = 0
    skipped = 0
    failed = 0

    for i, winery in enumerate(wineries):
        if winery.get("latitude") and winery.get("longitude"):
            skipped += 1
            continue

        address = winery.get("address")
        if not address:
            winery["latitude"] = NAPA_VALLEY_CENTER["lat"]
            winery["longitude"] = NAPA_VALLEY_CENTER["lng"]
            winery["geocode_quality"] = "default"
            failed += 1
            continue

        result = geocode_address(address)
        if result:
            winery["latitude"] = result["lat"]
            winery["longitude"] = result["lng"]
            winery["geocode_quality"] = "address"
            geocoded += 1
        else:
            city = winery.get("city", "Napa")
            fallback = geocode_address(f"{city}, CA")
            if fallback:
                winery["latitude"] = fallback["lat"]
                winery["longitude"] = fallback["lng"]
                winery["geocode_quality"] = "city"
            else:
                winery["latitude"] = NAPA_VALLEY_CENTER["lat"]
                winery["longitude"] = NAPA_VALLEY_CENTER["lng"]
                winery["geocode_quality"] = "default"
            failed += 1

        if (i + 1) % 10 == 0:
            print(f"  Progress: {i + 1}/{len(wineries)}")
        time.sleep(0.1)

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_FILE, "w") as f:
        json.dump(wineries, f, indent=2)

    print(f"Geocoded: {geocoded}, Skipped: {skipped}, Fallback: {failed}")
    print(f"Output: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
