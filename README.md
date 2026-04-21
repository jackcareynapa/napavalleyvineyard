# Napa Valley Winery Map

An interactive map of Napa Valley wineries, built by scraping [napavintners.com](https://napavintners.com/) and displaying structured winery profiles on a [Mapbox GL JS](https://www.mapbox.com/mapbox-gljs) map.

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt
npm install -g firecrawl-cli

# Add API keys to .env
# FIRECRAWL_API_KEY=fc-...
# MAPBOX_ACCESS_TOKEN=pk.ey...

# Run the data pipeline
python3 tools/parse_winery_data.py
python3 tools/geocode_wineries.py
python3 tools/build_geojson.py

# Serve the map
python3 -m http.server 8000 -d web
# Open http://localhost:8000
```

## Architecture

This project follows the **WAT framework** (Workflows, Agents, Tools):

```
workflows/
  scrape_wineries.md        # Step-by-step SOP for the full pipeline
tools/
  parse_winery_data.py      # Parse Firecrawl output → structured JSON
  geocode_wineries.py       # Geocode addresses via Mapbox Geocoding API
  build_geojson.py          # Assemble final GeoJSON for the map
web/
  index.html                # Interactive map page
  css/styles.css            # Wine-themed UI styling
  js/app.js                 # Mapbox map logic, filtering, interactivity
  js/config.js              # Mapbox access token (gitignored)
  data/wineries.geojson     # Generated winery dataset
.firecrawl/                 # Raw scrape outputs (gitignored)
.tmp/                       # Intermediate processing files (gitignored)
```

## Data Pipeline

```
firecrawl map/scrape  →  parse_winery_data.py  →  geocode_wineries.py  →  build_geojson.py
   (raw markdown)          (.tmp/wineries-raw)     (.tmp/wineries-geo)     (web/data/wineries.geojson)
```

1. **Discover & scrape** — Firecrawl CLI maps `napavalley.wine` to find winery profile URLs, then scrapes each profile page into markdown
2. **Parse** — Regex-based extraction pulls structured fields (name, address, AVAs, varietals, social links, etc.) from the markdown
3. **Geocode** — Mapbox Geocoding API converts street addresses to lat/lng coordinates
4. **Build** — Profiles are assembled into a GeoJSON FeatureCollection for the map

## Map Features

- **Clustered markers** that expand on zoom
- **Popup cards** with winery name, AVA, top varietals
- **Detail panel** with full profile: description, tasting info, contact, social links, features
- **Filters** by AVA appellation, wine varietal, and Napa Green certification
- **Text search** to find wineries by name
- **Responsive layout** with mobile bottom-sheet

## Winery Profile Fields

Each winery profile includes (where available):

| Field | Coverage |
|-------|----------|
| Name | 100% |
| Description | 99% |
| Website | 99% |
| Phone | 99% |
| Varietals | 95% |
| Appellations (AVAs) | 93% |
| Venue features | 86% |
| Social media | 84% |
| Logo image | 100% |
| Napa Green certified | 30% |

## Prerequisites

- **Python 3.10+** with `requests` and `python-dotenv`
- **Firecrawl CLI** — `npm install -g firecrawl-cli` ([docs](https://firecrawl.dev))
- **Mapbox account** — free tier covers map tiles and geocoding ([sign up](https://account.mapbox.com/))

## Re-running the Scrape

See `workflows/scrape_wineries.md` for the full SOP. The pipeline can be re-run monthly to pick up new wineries or updated profiles. Each run consumes Firecrawl credits (~1 per winery page).

## Deployment

The `web/` directory is fully static and can be deployed to GitHub Pages, Netlify, Vercel, or any static host. Before deploying, make sure `web/js/config.js` contains a valid Mapbox public token.
