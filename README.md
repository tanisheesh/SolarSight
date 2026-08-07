<p align="center">
  <svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 24 24"
       fill="none" stroke="#F59E0B" stroke-width="1.5"
       stroke-linecap="round" stroke-linejoin="round">
    <circle cx="12" cy="12" r="4"/>
    <path d="M12 2v2"/>
    <path d="M12 20v2"/>
    <path d="m4.93 4.93 1.41 1.41"/>
    <path d="m17.66 17.66 1.41 1.41"/>
    <path d="M2 12h2"/>
    <path d="M20 12h2"/>
    <path d="m6.34 17.66-1.41 1.41"/>
    <path d="m19.07 4.93-1.41 1.41"/>
  </svg>
</p>

<h1 align="center">Solar Sight</h1>

<p align="center">
  <strong>Rooftop solar energy potential mapping via satellite imagery and geospatial intelligence.</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/Streamlit-FF4B4B?style=flat-square&logo=streamlit&logoColor=white" alt="Streamlit">
  <img src="https://img.shields.io/badge/Google_Earth_Engine-4285F4?style=flat-square&logo=google&logoColor=white" alt="Google Earth Engine">
  <img src="https://img.shields.io/badge/geopandas-139C5A?style=flat-square" alt="GeoPandas">
  <img src="https://img.shields.io/badge/license-GPL--3.0-F59E0B?style=flat-square" alt="License">
</p>

---

## What is Solar Sight?

Solar Sight is a research-grade geospatial pipeline that quantifies rooftop photovoltaic potential at the individual building level across any geographic region — without field surveys or ground-truth instrumentation. By fusing Sentinel-2 multispectral imagery and MODIS thermal data from Google Earth Engine with OpenStreetMap building footprints and computer vision detection, it delivers per-building suitability scores, energy yield forecasts, and installation-priority rankings that urban planners and energy researchers can act on directly.

The system operates at two spatial scales: a 10 m Sentinel-2 mode for high-precision per-building analysis, and a 1 km MODIS mode for regional solar resource surveys — both accessible through a multi-page Streamlit web interface with interactive Folium maps.

---

## What you get

- **Per-building suitability ranking** — Five-factor composite score (irradiance, cloud frequency, rooftop area, accessibility, structural quality) with High / Medium / Low classification, exported as XLSX and GeoJSON.
- **Dual-resolution satellite pipeline** — Sentinel-2 at 10 m for building-scale precision; MODIS MOD11A1 at 1 km for regional climatology — all preprocessed serverside on Google Earth Engine.
- **Energy yield estimation** — Annual kWh forecast per building using the standard performance equation with configurable panel efficiency and system performance ratio.
- **Interactive web dashboard** — Nine-page Streamlit app with folium maps, building explorer, validation dashboard, and export manager; runs locally or deploys to Streamlit Cloud.
- **Statistical validation** — RMSE, R², MAE, bias with 95% confidence intervals and bootstrap resampling against reference data.

---

## Stack

| Layer | Tech |
|---|---|
| Language | Python 3.8+ |
| Satellite access | Google Earth Engine API (`earthengine-api`) |
| Geospatial | `geopandas` · `rasterio` · `shapely` · `pyproj` · `fiona` |
| Scientific computing | `numpy` · `scipy` · `pandas` · `scikit-learn` |
| Computer vision | `scikit-image` · `Pillow` |
| Cartographic output | `cartopy` · `matplotlib` · `seaborn` (300 DPI) |
| Interactive maps | `folium` · `streamlit-folium` |
| Web interface | `streamlit` |
| Testing | `pytest` · `hypothesis` (property-based) |
| Configuration | `PyYAML` · `python-dotenv` |

---

## Engineering Decisions

**Why Google Earth Engine over downloading raw imagery?**
GEE runs Sentinel-2 and MODIS preprocessing serverside on Google's infrastructure — no raw GeoTIFF downloads, no local storage requirements. This lets the system analyse arbitrarily large study areas on commodity hardware and removes the need to manage satellite data pipelines entirely.

**Why two satellite sources (Sentinel-2 + MODIS) rather than one?**
Sentinel-2 gives 10 m spatial resolution for building-scale analysis but has no long-term thermal product. MODIS provides daily 1 km Land Surface Temperature and a multi-year archive for regional cloud climatology. Fusing both gives precision where it matters (buildings) and context where breadth matters (regional solar resource).

**Why a weighted linear scoring model rather than ML for suitability?**
The five-factor weighted combination is fully auditable — every score traces directly to its input metrics. An ML approach would require labelled ground-truth data that is expensive and geographically limited. The deterministic model generalises to any location immediately and lets analysts adjust weights for local priorities (e.g., raising the cloud-frequency weight in monsoon regions).

**What would you do differently in v2?**
Replace the accessibility and structural-quality heuristics (currently based on building type and height proxies) with actual roof-type detection from high-resolution aerial imagery, and add real-time GEE task status polling so the Streamlit UI updates without page reloads.

---

## Pilot Study Results — Kattankulathur, Chennai

| Metric | Value |
|---|---|
| Buildings analysed | 51 |
| Total assessable rooftop area | 94,707 m² |
| Estimated annual energy yield | 4,769.8 MWh/yr |
| Aggregate installed capacity | 17.97 MW |
| Mean surface irradiance | 198.9 W/m² |

---

## Docs

| Document | Description |
|---|---|
| [PRD](docs/PRD.md) | Product requirements — goals, user stories, non-goals |
| [Architecture](docs/ARCHITECTURE.md) | System design, data flow, component breakdown |
| [Decisions](docs/DECISIONS.md) | Every major technical decision and why |
| [Setup](docs/SETUP.md) | Local dev setup, env vars, deployment |

---

## Author

**Tanish Poddar** — [tanisheesh.in](https://tanisheesh.in) · [LinkedIn](https://linkedin.com/in/tanisheesh) · [GitHub](https://github.com/tanisheesh)
