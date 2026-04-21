# Scrape Napa Valley Wineries

## Objective

Scrape all winery profiles from napavintners.com, enrich with external data, and produce a GeoJSON file for the interactive map.

## Prerequisites

- Firecrawl CLI installed and authenticated (`firecrawl --status` shows green)
- Mapbox access token in `.env` as `MAPBOX_ACCESS_TOKEN`
- Python 3.10+ with `requests` and `python-dotenv` installed (`pip install -r requirements.txt`)

## Credit Budget

Each Firecrawl operation costs credits. Plan credit usage before running:

| Operation | Est. Credits | Notes |
|-----------|-------------|-------|
| `map` | 1 | Discover URLs |
| `crawl` (N pages) | N | 1 credit per page |
| `search` (per query) | 1 | Enrichment queries |

Check remaining credits: `firecrawl --status`

## Pipeline Steps

### Step 1: Discover Winery URLs

```bash
firecrawl map "https://napavintners.com" --search "wineries" --limit 1000 \
  -o .firecrawl/winery-urls.txt
```

Review the output and filter for winery profile URLs (pattern: `/wineries/winery-slug/`).

### Step 2: Crawl Winery Profiles

```bash
firecrawl crawl "https://napavintners.com/wineries/" \
  --include-paths /wineries/ \
  --exclude-paths /wineries/index,/wineries/map \
  --limit 600 --max-depth 2 \
  --wait --progress \
  -o .firecrawl/wineries-crawl.json --pretty
```

**Credit note:** This consumes 1 credit per page crawled. With ~500 wineries, budget ~500 credits.

### Step 3: Enrich with External Data (Optional)

For wineries missing key fields (website, social media, acreage), search individually:

```bash
firecrawl search "WineryName Napa Valley winery" --limit 3 \
  -o .firecrawl/enrich/winery-name.json --json
```

Only run enrichment for wineries missing critical data. Each search costs 1 credit.

### Step 4: Parse Raw Data

```bash
python3 tools/parse_winery_data.py
```

- **Input:** `.firecrawl/wineries-crawl.json`
- **Output:** `.tmp/wineries-raw.json`

### Step 5: Geocode Addresses

```bash
python3 tools/geocode_wineries.py
```

- **Input:** `.tmp/wineries-raw.json`
- **Output:** `.tmp/wineries-geocoded.json`
- Uses Mapbox Geocoding API (free tier: 100k requests/month)

### Step 6: Build GeoJSON

```bash
python3 tools/build_geojson.py
```

- **Input:** `.tmp/wineries-geocoded.json`
- **Output:** `web/data/wineries.geojson`

## Verification

1. Check record count: `python3 -c "import json; d=json.load(open('web/data/wineries.geojson')); print(len(d['features']), 'wineries')"`
2. Spot-check 5 profiles for completeness (name, address, coordinates, wines)
3. Open `web/index.html` and confirm markers appear on the map

## Deployment

1. Serve locally: `python3 -m http.server 8000 -d web`
2. For GitHub Pages: push `web/` contents and configure Pages to serve from it

## Re-run Cadence

Monthly refresh recommended. The full pipeline (Steps 1-6) can be re-run to pick up new wineries or updated profiles.

## Edge Cases & Lessons Learned

- napavintners.com may paginate the winery directory -- `firecrawl crawl` handles this automatically
- Some wineries have minimal profiles (no address, no wines listed) -- these are kept but flagged with incomplete data
- Geocoding failures default to Napa Valley center coordinates (38.5025, -122.2654) and are flagged for manual review
