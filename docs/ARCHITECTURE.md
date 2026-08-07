# Solar Sight — Architecture

<!--
Companion to PRD.md.
PRD says WHAT the system does. This says HOW.
Audience: an engineer who needs to understand the system well
enough to build it, debug it, or extend it.
-->

---

## 1. Stack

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

## 2. Components

```
MinorProject/
  data_extraction/      GEE auth + Sentinel-2 MSI + MODIS MOD11A1 ingestion
  data_processing/      Irradiance, cloud cover, solar yield calculations
  building_detection/   OSM Overpass + CV-based building footprint extraction
  suitability_analysis/ Regional weighted scoring and spatial classification
  precision_analysis/   Building-level five-factor scoring and ranking
  rooftop_analysis/     Panel layout optimisation and shading loss modelling
  temporal_analysis/    Time-series change detection across satellite archives
  validation/           RMSE, R², MAE, bias with 95% confidence intervals
  visualization/        Cartopy/matplotlib map generation (300 DPI PNG)
  pipeline/             PipelineController with dependency resolution and progress tracking
  config/               SystemConfiguration dataclass (JSON/YAML, validated)
  utils/                Chunked raster processing, output manager, structured logging
  streamlit_app/        9-page interactive web application
```

### data_extraction

Handles all satellite data ingestion. `gee_auth.py` supports both service-account JSON key and interactive OAuth; on Streamlit Cloud it reads credentials from `st.secrets`. `sentinel2_extractor.py` pulls Sentinel-2 Level-2A at 10 m resolution; `modis_extractor.py` pulls MOD11A1 Land Surface Temperature at 1 km/day. All preprocessing (cloud masking, compositing, export) executes serverside on GEE — no raw imagery is downloaded.

### data_processing

Converts raw satellite bands into analysis-ready metrics: annual mean surface irradiance (W/m²) from Sentinel-2 NIR/Red bands, cloud occlusion frequency from the cloud mask layer, and peak sun hours for yield estimation. `data_cleaning.py` applies outlier detection and fills gaps below the configured missing-data threshold.

### building_detection

Two-stage ensemble for building footprint extraction. `osm_integration.py` queries the OpenStreetMap Overpass API for vector building polygons. Where OSM coverage is sparse, `cv_detection.py` applies NDVI-differencing and morphological operations on Sentinel-2 imagery to identify rooftop candidates. Results are merged into a single `GeoDataFrame`.

### suitability_analysis

Regional scoring engine. `SuitabilityScorer` normalises irradiance and cloud-frequency arrays to [0, 1], computes a weighted linear composite score, then classifies each pixel into High / Medium / Low categories. Supports batch scoring across multiple weight configurations and sensitivity analysis via random weight perturbation.

### precision_analysis

Building-level scoring at 10 m resolution. `PrecisionScorer` computes five independently normalised factors — solar irradiance, cloud frequency, rooftop area, accessibility, and structural quality — and combines them into a composite score ∈ [0, 1]. `building_ranker.py` sorts buildings and writes the ranked output table.

### rooftop_analysis

Per-building panel layout. `panel_optimizer.py` computes maximum panel count given usable rooftop area and standard panel dimensions. `shading_calculator.py` estimates annual shading loss from neighbouring structures using geometric shadow modelling.

### validation

Statistical accuracy assessment. `StatisticalValidator` computes RMSE, R², MAE, bias, Pearson correlation, and 95% bootstrap confidence intervals against reference irradiance data when available. Falls back gracefully if no reference data is provided.

### pipeline

`PipelineController` orchestrates the full run: defines six tasks (`data_extraction` → `data_processing` → `suitability_analysis` + `validation` → `visualization` → `output_generation`) with explicit dependency edges, resolves ready tasks at each step, tracks progress, and writes a structured JSON summary on completion.

### streamlit_app

Nine-page interactive app (`Home`, `Analysis`, `Visualization`, `Building Explorer`, `Export`, `Analysis Tools`, `Advanced Analysis`, `Validation`, `Comprehensive Output`). Session state is centralised in `session_state.py`; results are cached via `st.cache_data`. The app supports both fresh analysis and loading of previously exported GeoJSON/CSV results.

---

## 3. Data Flow

```
[User sets bounds + date range in Streamlit UI]
        │
        ▼
[GEEAuthenticator] ── service-account JSON or OAuth ──▶ ee.Initialize()
        │
        ▼
[Sentinel-2 extractor] ── cloud-masked composite ──▶ 10 m irradiance raster
[MODIS extractor]      ── MOD11A1 annual mean   ──▶  1 km thermal raster
        │
        ▼
[DataProcessor] ── irradiance + cloud frequency arrays ──▶ numpy arrays
        │
        ▼
[BuildingDetector] ── OSM polygons + CV candidates ──▶ GeoDataFrame
        │
        ▼
[PrecisionScorer] ── per-building 5-factor score ──▶ ranked GeoDataFrame
        │
        ├──▶ [SuitabilityAnalyzer]  regional MODIS scores + classification map
        ├──▶ [StatisticalValidator] RMSE / R² / bias report (if reference data)
        └──▶ [MapGenerator]         300 DPI PNG maps (suitability, irradiance, top-10)
        │
        ▼
[OutputManager] ── building_rankings.xlsx + buildings.geojson + maps/ ──▶ outputs/<run>/
        │
        ▼
[Streamlit UI] ── interactive folium maps + building explorer + export panel
```

1. User specifies geographic bounds, temporal window, and scoring weights in the Analysis page.
2. `GEEAuthenticator` authenticates with Google Earth Engine (service account or interactive OAuth).
3. Sentinel-2 and MODIS extractors pull cloud-masked composites serverside; results arrive as pixel arrays.
4. `DataProcessor` converts raw bands to irradiance (W/m²) and cloud frequency, then cleans missing data.
5. `BuildingDetector` queries OSM for polygons; falls back to CV detection where coverage is absent.
6. `PrecisionScorer` computes per-building composite scores; `SuitabilityAnalyzer` maps regional scores.
7. `StatisticalValidator` computes accuracy metrics if reference data is available.
8. `MapGenerator` renders 300 DPI choropleth maps via Cartopy.
9. `OutputManager` writes XLSX rankings, GeoJSON footprints, and PNG maps to a timestamped output directory.
10. Streamlit renders results as interactive folium maps, sortable tables, and export buttons.

---

## 4. Configuration Schema

Configuration is passed as a `SystemConfiguration` dataclass, serialisable to JSON or YAML:

- `study_area_bounds` — `(min_lat, max_lat, min_lon, max_lon)` in EPSG:4326
- `temporal_range` — `("YYYY-MM-DD", "YYYY-MM-DD")` start and end dates
- `processing_parameters` — `spatial_resolution` (m), `cloud_threshold` (0–1), `temporal_aggregation`, `missing_data_threshold`, `outlier_detection`, `smoothing_kernel_size`
- `scoring_weights` — `solar_irradiance` + `cloud_frequency` must sum to 1.0 (regional mode); precision mode uses five factors summing to 1.0
- `output_settings` — `base_dir`, `map_resolution` (DPI), `image_format`, `coordinate_system`, `color_scheme`

**Scoring weights (precision mode):**

| Factor | Default weight |
|---|---|
| Solar irradiance | 35% |
| Cloud frequency | 20% |
| Rooftop area | 15% |
| Accessibility | 15% |
| Structural quality | 15% |

**Classification thresholds:** High ≥ 0.70 · Medium 0.40–0.70 · Low < 0.40

---

## 5. Output Artefacts

Each analysis run writes a structured directory under `outputs/<location>_<timestamp>/`:

```
outputs/<run>/
├── building_rankings.xlsx     # Ranked building table with all metrics
├── buildings.geojson          # Vector footprints (EPSG:4326)
├── pipeline_summary.json      # Full execution log and statistics
├── metadata.json              # Config snapshot + data sources
├── manifest.json              # File inventory
└── maps/
    ├── high_resolution/       # 300 DPI PNG maps
    │   ├── suitability_map.png
    │   ├── irradiance_map.png
    │   └── cloud_cover_map.png
    └── thumbnails/            # 150 DPI for web display
```

---

## 6. Security

- **API keys:** `GEE_PROJECT_ID`, `GEE_SERVICE_ACCOUNT_KEY`, `GOOGLE_MAPS_API_KEY` in `.env` (gitignored). On Streamlit Cloud, credentials are stored in `st.secrets` — never committed.
- **Service account key:** Written to a temporary file at runtime on Streamlit Cloud; `_temp_key_file` is an ephemeral OS temp path not accessible to other processes.
- **No user authentication:** The application is single-user (local or personal cloud deploy) — no multi-tenancy, no session tokens.

---

## 7. Error Handling and Reliability

| Failure | Behaviour |
|---|---|
| GEE authentication fails | Exponential backoff (3 retries, 2× delay); raises `RuntimeError` on final failure |
| GEE validation test fails | `_validate_connection` logs error and returns `False`; pipeline halts before data extraction |
| Reference data unavailable | `validation` task catches exception, returns `reference_data_available: False`, pipeline continues |
| Pipeline task fails | `PipelineController` marks task failed, logs error, halts dependent tasks; summary records failure |
| Missing satellite data | `data_cleaning.py` fills gaps below `missing_data_threshold`; warns and skips pixels above threshold |

---

## 8. Deployment

1. **Local:** `streamlit run streamlit_app/app.py` — credentials from `.env`.
2. **Streamlit Cloud:** Push repo; set `gee_service_account_key` and `GEE_PROJECT_ID` in Streamlit Secrets. `GEEAuthenticator` reads `st.secrets` automatically.
3. **Dependencies:** Geospatial libraries (GDAL, Fiona, Rasterio, GeoPandas) must be installed via `conda` on Windows before `pip install -r requirements.txt`.

---

## 9. Explicit Scope Cuts

- **Real-time GEE task polling** — GEE export jobs are fire-and-forget; no webhook or async status update to the UI.
- **Multi-tenant / multi-user support** — Single-user scope only; no per-user auth, billing, or rate limiting.
- **Jira / project management integration** — Output is files only; no ticketing or workflow integration.
- **Automated roof-type detection from aerial imagery** — Accessibility and structural quality scores use building-type and height heuristics rather than actual roof imagery.
