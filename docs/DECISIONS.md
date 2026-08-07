# Engineering Decisions — Solar Sight

<!--
This is for technical interviewers and senior engineers who want to understand
WHY the system is built the way it is. Every entry answers a question an
interviewer might ask.
-->

---

## Decision 1 — Google Earth Engine for satellite access instead of direct imagery download

**Context:** The system needs multi-year Sentinel-2 and MODIS archives for any geographic region. Options were: (a) download raw GeoTIFFs from Copernicus/USGS, process locally, or (b) use the Google Earth Engine Python API to preprocess serverside.

**Decision:** Google Earth Engine for all satellite data access and preprocessing.

**Reason:** GEE runs cloud masking, compositing, and pixel aggregation on Google's infrastructure. A full year of Sentinel-2 imagery for even a 1 km² area runs into tens of gigabytes; downloading and managing that locally on student hardware is impractical. GEE returns only the final computed arrays (irradiance, cloud frequency) — typically a few MB. The free research tier covers the entire pilot study workload.

**Tradeoff:** The pipeline has a hard dependency on GEE availability and an active GEE project. If the GEE API is down or the project quota is exceeded, the pipeline cannot extract data. There is no offline fallback for data extraction.

---

## Decision 2 — Deterministic weighted linear scoring model over a machine learning classifier

**Context:** The suitability score needs to rank buildings by solar installation viability. Options were: (a) train a supervised ML model (e.g., random forest) on labelled rooftop data, or (b) design a transparent weighted linear combination of normalised metrics.

**Decision:** Weighted linear scoring with five independently normalised factors.

**Reason:** Labelled ground-truth data for rooftop solar suitability is expensive and geographically constrained — there is no public dataset covering arbitrary Indian urban areas. The linear model generalises to any location immediately, requires no training data, and produces fully auditable scores: every result traces directly to its input metrics and weights. Analysts can also adjust weights for local priorities (e.g., raise the cloud-frequency weight for monsoon-belt cities) without retraining.

**Tradeoff:** The model cannot learn non-linear interactions between factors or adapt to data patterns it has not been explicitly designed for. Structural quality and accessibility scores rely on building-type and height heuristics rather than actual roof inspection — they are proxies, not measurements.

---

## Decision 3 — Two-stage building detection (OSM primary, CV fallback)

**Context:** Building footprints are required for per-building analysis. Options were: (a) OSM Overpass API only, (b) CV detection from Sentinel-2 only, or (c) a hybrid that uses OSM where available and falls back to CV detection where not.

**Decision:** OSM Overpass API primary; spectral index + morphological CV detection as fallback.

**Reason:** OSM vector polygons carry building metadata (type, height, levels) that the scoring model uses directly. They are also geometrically accurate in well-mapped areas (Indian cities with active OSM communities). Pure CV detection from 10 m Sentinel-2 is approximate and produces no metadata. The hybrid gives the best of both: metadata-rich polygons in mapped areas, reasonable coverage in unmapped ones.

**Tradeoff:** OSM quality varies significantly. In informal settlements and rural areas, OSM coverage is sparse and the CV fallback produces cruder footprints with no metadata — accessibility and structural quality scores fall back to defaults for those buildings. The CV detector also has false positives on large paved surfaces (roads, plazas).

---

## Decision 4 — Chunked raster processing via rasterio windowed reads

**Context:** Raster processing of large study areas can exhaust RAM if entire arrays are loaded at once. Sentinel-2 at 10 m over a 10 km × 10 km area produces ~100 M pixel arrays.

**Decision:** All raster operations use `rasterio` windowed (tiled) reads with configurable chunk size.

**Reason:** Windowed reads allow the processing pipeline to analyse study areas of arbitrary size on commodity hardware with 8–16 GB RAM. The processing pipeline in `utils/chunked_processing.py` iterates over spatial tiles, processes each independently, and concatenates results — memory usage stays proportional to tile size, not study area size.

**Tradeoff:** Chunked processing adds code complexity and requires careful handling of tile boundaries (edge effects). Some spatial statistics (e.g., global normalisation ranges) require a first pass to compute min/max before the scoring pass — this doubles the I/O for those operations.

---

## Decision 5 — Property-based testing with Hypothesis over example-based tests only

**Context:** The scoring and normalisation functions must satisfy mathematical invariants (scores always ∈ [0, 1], weights always sum to 1.0, normalised metrics always ∈ [0, 1]) across all possible valid inputs, not just hand-crafted examples.

**Decision:** Use the `hypothesis` library for property-based tests alongside standard `pytest` unit tests.

**Reason:** Example-based tests cover known edge cases but cannot discover unexpected failure modes with unusual input distributions (e.g., all-zero irradiance arrays, arrays with a single valid pixel, negative cloud frequencies from sensor artefacts). `hypothesis` generates hundreds of random inputs per test run and shrinks failures to minimal reproducible examples automatically. This caught several off-by-one errors in the normalisation clipping logic during development.

**Tradeoff:** Property-based tests are slower than example-based tests and require careful strategy design to generate valid numpy arrays. The test suite takes significantly longer to run than a pure example-based suite, which makes pre-commit hooks impractical without a reduced test profile.

---

## What I'd do differently in v2

- **Replace accessibility / structural heuristics with real aerial imagery** — The current proxies (building type → accessibility score, building type → roof slope) are informed guesses. Sub-metre aerial or commercial satellite imagery would allow actual roof-type classification, dramatically improving the precision of those two scoring factors.
- **Add async GEE task polling** — The current pipeline blocks until GEE computation completes. For large study areas this can take minutes with no UI feedback. A proper async task queue with WebSocket status updates would make the Streamlit app feel responsive.
- **Tighten the CV building detector** — The current NDVI-differencing detector has a meaningful false-positive rate on paved surfaces. A lightweight semantic segmentation model (e.g., a small U-Net trained on a labelled OSM tile) would improve precision without requiring full imagery download.
- **Add nonce-based CSP** — Streamlit's hydration currently requires `unsafe-inline` scripts. A proper nonce-based Content Security Policy would close that XSS surface if the app is ever exposed on a shared domain.

---

## Explicit non-decisions (deferred to v2)

| Feature | Why deferred |
|---|---|
| Real-time / near-real-time satellite data | Archived GEE collections are sufficient for annual suitability assessment; real-time adds quota complexity without clear benefit at this study scale |
| Multi-tenant user accounts | Single-user scope covers all research and portfolio use cases; per-user auth and billing would require a separate backend service |
| GHI / DNI / DHI decomposition | Annual mean irradiance from Sentinel-2 NIR proxy is adequate for relative ranking; decomposition into direct and diffuse components is v2 for absolute yield accuracy |
| Panel procurement / installer matching | Out of scope — the system produces analytical rankings, not a commercial workflow tool |
