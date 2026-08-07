# Local Setup — Solar Sight

> This guide is for running Solar Sight locally or deploying it to Streamlit Cloud.

---

## Prerequisites

- Python 3.8+
- A Google Earth Engine account with an active project (free for research use — register at [earthengine.google.com](https://earthengine.google.com))
- A GEE service account JSON key **or** interactive GEE authentication
- `conda` (recommended on Windows for geospatial dependencies)

---

## 1. Clone and install

```bash
git clone https://github.com/tanisheesh/solar-sight
cd solar-sight
```

**Windows (recommended):** Install geospatial libraries via conda first, then pip:

```bash
conda install -c conda-forge gdal fiona rasterio geopandas shapely pyproj cartopy
pip install -r requirements.txt
```

**Linux / macOS:**

```bash
pip install -r requirements.txt
```

---

## 2. Environment variables

Copy `.env.example` to `.env` (or create `.env`) and fill in the values:

```bash
cp .env.example .env
```

| Variable | Where to get it |
|---|---|
| `GEE_PROJECT_ID` | [Google Cloud Console](https://console.cloud.google.com) → your GEE-enabled project → Project ID |
| `GEE_SERVICE_ACCOUNT_KEY` | GEE Console → Service Accounts → create key → download JSON → save as `service-account-key.json` in project root |
| `GOOGLE_MAPS_API_KEY` | Google Cloud Console → APIs & Services → Credentials → Create API key (Maps JavaScript API) |

Example `.env`:

```
GEE_PROJECT_ID=my-gee-project-id
GEE_SERVICE_ACCOUNT_KEY=service-account-key.json
GOOGLE_MAPS_API_KEY=your_maps_api_key_here
```

> **Note:** `service-account-key.json` is gitignored. Never commit it.
> If you do not have a service account key, the app will fall back to interactive GEE authentication (`ee.Authenticate()`) on first run.

---

## 3. Run locally

```bash
streamlit run streamlit_app/app.py
```

Solar Sight will open at `http://localhost:8501`.

To run the Kattankulathur pilot study reproducibility script directly (no Streamlit):

```bash
python run_kattankulathur.py
```

Outputs are written to `outputs/kattankulathur_<timestamp>/`.

---

## 4. Deploying to Streamlit Cloud

1. Push the repository to GitHub (ensure `service-account-key.json` and `.env` are gitignored).
2. Connect the repo in [share.streamlit.io](https://share.streamlit.io).
3. Set the following secrets in **App settings → Secrets**:

```toml
GEE_PROJECT_ID = "your-project-id"

[gee_service_account_key]
type = "service_account"
project_id = "your-project-id"
private_key_id = "..."
private_key = "-----BEGIN RSA PRIVATE KEY-----\n..."
client_email = "your-sa@your-project.iam.gserviceaccount.com"
# ... remaining fields from the service account JSON
```

The `GEEAuthenticator` reads `st.secrets` automatically when running on Streamlit Cloud.

---

## 5. Running the test suite

```bash
pytest
```

For property-based tests with more examples (slower but more thorough):

```bash
pytest --hypothesis-seed=0
```

---

## Known local-only limitations

- **GEE interactive auth** — If no service account key is present, `ee.Authenticate()` opens a browser window. This does not work headlessly (e.g., in Docker without a browser). Use a service account key for headless environments.
- **Cartopy on Windows** — Cartopy requires compiled C extensions. If `pip install` fails, install via `conda install -c conda-forge cartopy`.
- **Large study areas** — GEE free-tier export quotas apply. Very large bounding boxes (> ~100 km²) may hit quota limits or take > 10 minutes to process.
- **GDAL on Windows** — GDAL wheel installation via pip can fail on Windows. The `conda` route in step 1 is strongly recommended.
