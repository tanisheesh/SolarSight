# Solar Sight — Product Requirements Document

**Status:** Final
**Owner:** Tanish Poddar
**One-liner:** A modular geospatial pipeline that maps rooftop solar energy potential at the building level using freely available satellite imagery — no field surveys required.

---

## 1. Problem

Rapid rooftop solar deployment across urban India is constrained by the cost of site-by-site physical assessments. Existing regional solar atlases (e.g., NRSC Solar Atlas) operate at 1 km or coarser resolution and provide no actionable intelligence about individual buildings. Municipal authorities and energy developers cannot prioritise installations without per-building data, and commissioning ground surveys at scale is prohibitively expensive. The gap is a lack of sub-10 m suitability intelligence that can be generated on demand for any location without boots-on-ground fieldwork.

---

## 2. Goals (v1 / MVP)

1. Accept a geographic bounding box and date range as inputs; require no field data.
2. Extract Sentinel-2 (10 m) and MODIS (1 km) satellite data serverside via Google Earth Engine — no raw imagery download.
3. Detect building footprints from OpenStreetMap; fall back to CV detection where OSM coverage is absent.
4. Compute per-building suitability scores using a five-factor weighted model and classify buildings as High / Medium / Low.
5. Estimate annual energy yield and installed capacity per building using standard PV performance equations.
6. Export results as XLSX rankings, GeoJSON footprints, and 300 DPI cartographic maps.
7. Expose all functionality through a multi-page Streamlit web application deployable to Streamlit Cloud.
8. Validate computed irradiance against reference data with RMSE, R², and bias statistics when reference data is available.

---

## 3. Non-Goals (explicit scope cuts)

- **Real-time satellite data** — The pipeline uses archived GEE image collections, not live feeds. Near-real-time tasking is a v2 concern.
- **Automated panel procurement / installer matching** — Output is analytical intelligence, not a marketplace or workflow tool.
- **Multi-tenant user accounts** — The application is single-user (local or personal cloud deploy). Per-user billing and auth are deferred.
- **Jira / project management integration** — Results are file-based outputs; ticket creation is out of scope.
- **Actual roof structural inspection** — Structural quality scores are computed from building-type and height proxies; physical inspection is explicitly not replaced by v1.

---

## 4. Users

**Primary:** Urban energy researchers and municipal planners who need building-scale solar suitability data for a specific area, without budget for physical surveys.

**Secondary:** Recruiters and technical reviewers evaluating this as a portfolio project — the live Streamlit app must work end-to-end on a real geographic area.

**Tertiary:** Academic users replicating or extending the Kattankulathur pilot study using the reproducibility script.

---

## 5. User Stories

1. *As an energy researcher,* I want to specify a bounding box and date range and receive a ranked list of buildings by solar suitability, so that I can prioritise which rooftops to assess for PV installation.
2. *As a municipal planner,* I want to see an interactive map of suitability classifications across my study area, so that I can identify zones of concentrated high-suitability buildings at a glance.
3. *As a researcher,* I want to download the building rankings as an XLSX file and the footprints as GeoJSON, so that I can import them into GIS software for further analysis.
4. *As a technical reviewer,* I want to load a previously exported result set into the app and explore it without re-running the full pipeline, so that I can evaluate the system without a GEE account.
5. *As a researcher,* I want to run the Kattankulathur reproducibility script and obtain the same ranked outputs as documented in the pilot study, so that I can verify correctness and extend the methodology.
6. *As a user,* I want the validation dashboard to show RMSE and R² statistics when reference data is available, so that I can quantify the accuracy of the satellite-derived irradiance estimates.

---

## 6. Functional Requirements

### 6.1 Data Extraction

- The system must authenticate with Google Earth Engine using a service account JSON key or interactive OAuth.
- On Streamlit Cloud, credentials must be loaded from `st.secrets` without user intervention.
- Sentinel-2 Level-2A imagery must be pulled at 10 m resolution with cloud masking applied serverside.
- MODIS MOD11A1 Land Surface Temperature must be pulled at 1 km resolution for thermal climatology.
- Authentication must retry up to 3 times with exponential backoff before raising an error.

### 6.2 Building Detection

- The system must query the OpenStreetMap Overpass API for building polygons within the study area.
- Where OSM coverage is below a configurable threshold, the system must fall back to CV-based detection using NDVI differencing and morphological operations on Sentinel-2 imagery.
- Results from both sources must be merged into a single GeoDataFrame in EPSG:4326.

### 6.3 Suitability Scoring

- Each detected building must receive a composite suitability score ∈ [0, 1] computed from five factors: solar irradiance, cloud frequency, rooftop area, accessibility, and structural quality.
- Factor weights must be configurable; weights must sum to 1.0 and be validated at load time.
- Each building must be classified as High (≥ 0.70), Medium (0.40–0.70), or Low (< 0.40).
- Annual energy yield (kWh/yr) and installed capacity (kW) must be estimated per building using the standard PV performance equation with configurable panel efficiency and performance ratio.

### 6.4 Regional Analysis

- The system must produce a regional suitability raster using MODIS-derived irradiance and cloud frequency with configurable weighting.
- Regional scores must be classified and rendered as a choropleth map.

### 6.5 Output and Export

- Each run must write a timestamped output directory containing: `building_rankings.xlsx`, `buildings.geojson`, `pipeline_summary.json`, `metadata.json`, a file manifest, and 300 DPI PNG maps.
- The Streamlit app must allow export of rankings and GeoJSON from the Export page without re-running the pipeline.

### 6.6 Validation

- The validation module must compute RMSE, R², MAE, Pearson correlation, bias, and 95% bootstrap confidence intervals against reference irradiance data.
- If no reference data is available, the validation task must complete gracefully and report `reference_data_available: False`.

### 6.7 Web Interface

- The Streamlit app must expose: Home, Analysis, Visualization, Building Explorer, Export, Analysis Tools, Advanced Analysis, Validation, and Comprehensive Output pages.
- The app must support loading previously exported GeoJSON/CSV results without re-running the pipeline.
- Interactive maps must use Folium with clickable building markers showing per-building metrics.

---

## 7. Non-Functional Requirements

- **Latency:** Full pipeline for a small urban area (< 1 km²) must complete within 5 minutes on a standard laptop with a stable GEE connection.
- **Memory:** Raster processing must use chunked tile operations (`rasterio` windowed reads) so that arbitrarily large study areas do not exhaust RAM.
- **Security:** All API keys stored in `.env` (gitignored) locally; in `st.secrets` on Streamlit Cloud. Service account key written to ephemeral temp file only. Keys never logged.
- **Reliability:** Every pipeline task either completes, retries (GEE auth), or fails with a logged error that is captured in the pipeline summary — no silent failures.
- **Reproducibility:** Configuration is serialised to JSON alongside every output run; the Kattankulathur pilot can be re-run with `run_kattankulathur.py`.
- **Test coverage:** Property-based tests via `hypothesis` verify scoring invariants (scores always ∈ [0, 1], weights always sum to 1.0, etc.) across stochastic inputs.

---

## 8. Success Metrics

| Metric | Target |
|---|---|
| Pilot study reproducibility | `run_kattankulathur.py` produces rankings within ±5% of documented values |
| End-to-end pipeline completion | Small study area (< 50 buildings) completes without error |
| Validation RMSE | < 50 W/m² against available reference irradiance data |
| Streamlit app usability | Technical reviewer can load, explore, and export pilot results without reading source code |

---

## 9. Risks and Open Questions

- **GEE API rate limits** — Free-tier GEE accounts have export quotas. Mitigated by serverside computation (no raw download) and on-demand pipeline execution (not per-page-load).
- **OSM coverage gaps** — OSM building data is sparse in rural and informal settlement areas. Mitigated by CV-based fallback detection.
- **Sentinel-2 cloud contamination** — High cloud cover during monsoon periods (Tamil Nadu northeast monsoon) reduces usable imagery. Mitigated by annual compositing and cloud-frequency factor in the scoring model.
- **Open question:** Should the accessibility and structural quality scores be replaced with actual aerial imagery analysis rather than building-type heuristics in v2?

---

## 10. v2 Candidates

- **Real aerial / very high resolution imagery** — Replace CV heuristics with actual roof-type and material detection from sub-1 m imagery (e.g., Google Maps Static API or commercial sources).
- **Real-time GEE task status polling** — Async pipeline with WebSocket or polling endpoint so Streamlit UI updates without page reloads during long exports.
- **Multi-region comparison dashboard** — Side-by-side suitability comparison across multiple bounding boxes in a single session.
- **Solar irradiance time-series** — Monthly or seasonal breakdown of irradiance variability per building, not just annual mean.
- **GHI / DNI / DHI decomposition** — Use PVGIS or NASA POWER as a complementary irradiance source for cross-validation and direct normal irradiance estimates.
