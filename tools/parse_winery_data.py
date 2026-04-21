"""
Parse raw Firecrawl winery profile data into structured JSON.

Input:  .firecrawl/wineries-crawl.json  (crawl results)
        .firecrawl/profiles/*.json      (individual scrape results)
Output: .tmp/wineries-raw.json
"""

import json
import os
import re
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CRAWL_FILE = PROJECT_ROOT / ".firecrawl" / "wineries-crawl.json"
PROFILES_DIR = PROJECT_ROOT / ".firecrawl" / "profiles"
OUTPUT_FILE = PROJECT_ROOT / ".tmp" / "wineries-raw.json"


def extract_section(md: str, heading: str, level: int = 2) -> str:
    """Extract text between a heading and the next heading of same or higher level."""
    prefix = "#" * level
    pattern = rf"^{prefix}\s+{re.escape(heading)}\s*\n(.*?)(?=^{'#' * level}\s|\Z)"
    match = re.search(pattern, md, re.MULTILINE | re.DOTALL)
    return match.group(1).strip() if match else ""


def extract_list_items(text: str) -> list[str]:
    """Pull markdown list items from a block of text."""
    items = re.findall(r"^[-*]\s+(.+)$", text, re.MULTILINE)
    return [i.strip() for i in items if i.strip() and i.strip() != "View Details"]


def extract_link(text: str) -> str | None:
    """Extract the first markdown link URL from text."""
    match = re.search(r"\[.*?\]\((https?://[^\s)]+)", text)
    return match.group(1) if match else None


def clean_url(url: str) -> str:
    """Strip UTM parameters from a URL."""
    return re.sub(r"[?&]utm_[^&]*", "", url).rstrip("?&")


CITY_TO_AVA = {
    "Angwin": "Howell Mountain",
    "Calistoga": "Calistoga",
    "Napa": "Napa Valley",
    "Oakville": "Oakville",
    "Rutherford": "Rutherford",
    "Saint Helena": "St. Helena",
    "St. Helena": "St. Helena",
    "Yountville": "Yountville",
    "Pope Valley": "Napa Valley",
    "Sonoma": "Napa Valley",
}


def pick_appellation(appellations: list[str], city: str | None) -> str | None:
    """Select a single appellation from a list, using city as a hint."""
    if not appellations and not city:
        return None

    if city:
        city_ava = CITY_TO_AVA.get(city)
        if city_ava and city_ava in appellations:
            return city_ava

    specific = [a for a in appellations if a != "Napa Valley"]
    if specific:
        return specific[0]

    if appellations:
        return appellations[0]

    return CITY_TO_AVA.get(city) if city else None


def parse_profile(md: str, links: list[str] | None = None, source_url: str = "") -> dict | None:
    """Parse a single winery profile from its markdown content."""
    lines = md.split("\n")

    name = None
    for line in lines:
        if line.startswith("# ") and "Wineries" not in line:
            name = line.lstrip("# ").strip()
            break
    if not name:
        return None

    slug = source_url.rstrip("/").split("/")[-1] if source_url else re.sub(r"\W+", "_", name)

    hours_section = extract_section(md, "Hours")
    hours = hours_section.split("\n")[0].strip() if hours_section else None

    phone_section = extract_section(md, "Phone")
    phone_match = re.search(r"[\d(][\d\s().-]{7,}", phone_section)
    phone = phone_match.group(0).strip() if phone_match else None

    online_section = extract_section(md, "Online")
    website = None
    if online_section:
        url = extract_link(online_section)
        if url:
            website = clean_url(url)

    connect_section = extract_section(md, "Connect")
    social_media = {}
    if connect_section:
        for platform in ["Facebook", "Instagram", "Twitter", "YouTube", "TikTok"]:
            match = re.search(rf"\[{platform}\]\((https?://[^\s)]+)", connect_section, re.IGNORECASE)
            if match:
                social_media[platform.lower()] = match.group(1)

    appellations_text = extract_section(md, "Appellations", level=3)
    appellations = extract_list_items(appellations_text)

    varietals_text = extract_section(md, "Varietals", level=3)
    varietals = extract_list_items(varietals_text)

    about = extract_section(md, "About Us")
    about = re.sub(r"\[.*?\]\(.*?\)", "", about).strip()
    about = re.sub(r"\n{2,}", "\n", about).strip()

    location_section = extract_section(md, "Location")
    address_lines = []
    city = state = zipcode = None
    junk_phrases = [
        "address not available", "view all our", "stay up to date",
        "email", "postal code", "join", "this website is presented",
        "winery features", "winery map", "customize your",
    ]
    if location_section:
        loc_lines = [l.strip() for l in location_section.split("\n")
                     if l.strip() and not l.startswith("#") and not l.startswith("[")
                     and "Trip Planner" not in l and "Winery Map" not in l
                     and "Add to Trip" not in l and "Explore" not in l]
        for line in loc_lines:
            if line == name:
                continue
            if any(j in line.lower() for j in junk_phrases):
                continue
            addr_match = re.match(r"^(.+),\s*([A-Z]{2})\s+(\d{5}(?:-\d{4})?)$", line)
            if addr_match:
                city = addr_match.group(1).strip()
                state = addr_match.group(2)
                zipcode = addr_match.group(3)
            elif re.match(r"^\d+\s", line) or re.match(r"^P\.?O\.?\s", line, re.IGNORECASE):
                address_lines.append(line)
            elif not city and re.match(r"^[A-Z][a-z]", line) and len(line) < 80:
                address_lines.append(line)

    street = ", ".join(address_lines) if address_lines else None
    full_address = None
    if street and city:
        full_address = f"{street}, {city}, {state} {zipcode}"
    elif street:
        full_address = street
    elif city:
        full_address = f"{city}, {state} {zipcode}"

    logo_match = re.search(r"!\[.*?\]\((https://napavintners\.org/images/[^\s)]+)\)", md)
    image_url = logo_match.group(1) if logo_match else None

    napa_green = "Certified Winery" in md or "Certified Vineyard" in md

    features_text = extract_section(md, "Features", level=3)
    features = extract_list_items(features_text)
    features = [f for f in features if f not in ["View Details"]]

    tasting_section = extract_section(md, "Tasting Experience")
    tasting_prices = re.findall(r"Tasting Price:\s*\$(\d+)", tasting_section)
    min_tasting_price = min(int(p) for p in tasting_prices) if tasting_prices else None

    appointment_only = "appointment only" in md.lower()[:500]

    appellation = pick_appellation(appellations, city)

    return {
        "name": name,
        "slug": slug,
        "description": about if about else None,
        "address": full_address,
        "street": street,
        "city": city,
        "state": state,
        "zip": zipcode,
        "appellation": appellation,
        "varietals": varietals if varietals else None,
        "hours": hours if hours else None,
        "appointment_only": appointment_only,
        "phone": phone,
        "website": website,
        "social_media": social_media if social_media else None,
        "image_url": image_url,
        "napa_green": napa_green,
        "features": features if features else None,
        "min_tasting_price": min_tasting_price,
        "source_url": source_url,
    }


def main():
    wineries = []
    seen_slugs = set()

    if CRAWL_FILE.exists():
        with open(CRAWL_FILE) as f:
            crawl_data = json.load(f)
        for page in crawl_data.get("data", []):
            md = page.get("markdown", "")
            source = page.get("metadata", {}).get("sourceURL", "")
            if "/winemakers/wineries/" not in source:
                continue
            profile = parse_profile(md, source_url=source)
            if profile and profile["slug"] not in seen_slugs:
                wineries.append(profile)
                seen_slugs.add(profile["slug"])

    if PROFILES_DIR.exists():
        for filepath in sorted(PROFILES_DIR.glob("*.json")):
            with open(filepath) as f:
                data = json.load(f)
            md = data.get("markdown", "")
            links = data.get("links", [])
            slug = filepath.stem
            source = f"https://napavalley.wine/winemakers/wineries/{slug}"
            if slug in seen_slugs:
                continue
            profile = parse_profile(md, links=links, source_url=source)
            if profile:
                wineries.append(profile)
                seen_slugs.add(profile["slug"])

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_FILE, "w") as f:
        json.dump(wineries, f, indent=2)

    complete = sum(1 for w in wineries if w.get("address"))
    print(f"Parsed {len(wineries)} wineries ({complete} with addresses)")


if __name__ == "__main__":
    main()
