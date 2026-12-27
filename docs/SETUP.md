# Local Setup — SolarSight

> **Just want to look?** The [live site](https://solarsight.tanisheesh.in) works without any setup.

---

## Prerequisites

- [`uv`](https://docs.astral.sh/uv/). It installs Python 3.12 if needed.
- For the website: Node.js 24 and [pnpm](https://pnpm.io).
- Optional: a Google Earth Engine project. Without it, SolarSight uses OpenStreetMap roofs only, without
  heights and clouds.

---

## 1. Clone and install

```bash
git clone https://github.com/tanisheesh/SolarSight
cd SolarSight
uv sync --all-extras
cp .env.example .env
```

---

## 2. Google Earth Engine

1. Create a project in the [Google Cloud console](https://console.cloud.google.com) and register it at
   [code.earthengine.google.com](https://code.earthengine.google.com).
2. Enable the Earth Engine API, create a service account with the role *Earth Engine Resource Viewer* and
   *Service Usage Consumer*, and download a JSON key.
3. Put the project ID and the path of the key into `.env`.

Never commit the key. `.gitignore` leaves out `.env` and `service-account-key.json`.

---

## 3. Environment variables

| Variable | Required | Default | Purpose |
|---|---|---|---|
| `GEE_PROJECT_ID` | For satellite data | none | Google Cloud project |
| `GEE_SERVICE_ACCOUNT_KEY` | For satellite data | none | Path of the key file, or its JSON text |
| `HTTP_USER_AGENT` | No | a generic name | Sent to OpenStreetMap and NASA |
| `MAX_AREA_KM2` | No | 1 | Largest area of one analysis |
| `ANALYSES_PER_HOUR` | No | 20 | Per visitor of the API |

The website reads its own from `web/.env.local`:

| Variable | Required | Default | Purpose |
|---|---|---|---|
| `API_URL` | For local analyses | none | Address of the local API |
| `NEXT_PUBLIC_APP_URL` | No | the live site | Address in links and the sitemap |
| `INDEXNOW_KEY` | No | none | Served at `/indexnow-key.txt` |

---

## 4. Run it

```bash
uv run uvicorn solarsight.api.app:app --port 8000   # API, first terminal

cd web                                              # website, second terminal
pnpm install
echo "API_URL=http://127.0.0.1:8000" > .env.local
pnpm dev                                            # http://localhost:3000
```

For the command line, see [USAGE.md](USAGE.md).

---

## 5. Checks

```bash
uv run ruff format --check . && uv run ruff check . && uv run mypy && uv run pytest
```

In `web/`:

```bash
pnpm exec playwright install chromium   # once
pnpm lint && pnpm format:check && pnpm typecheck && pnpm build && pnpm test && pnpm test:e2e
```

No test uses the network or a key.

---

## 6. Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `Google Earth Engine is not set up` | No project or key | Fill both variables in `.env` |
| `Google Earth Engine: the request failed` | The project is not registered or a role is missing | Repeat step 2 |
| `OpenStreetMap` in the warnings | Overpass is busy | Wait a minute and try again |
| `At most 1 km2 can be analysed at once` | The area is too large | Choose a smaller one or raise `MAX_AREA_KM2` |
| The local site shows an error for a new area | `API_URL` is missing or the API is not running | See step 4 |
| `Executable doesn't exist` from Playwright | The browser is missing | `pnpm exec playwright install chromium` |

---

<div align="center">

<h3>Tanish Poddar</h3>

<a href="https://tanisheesh.in"><img src="https://img.shields.io/badge/Website-tanisheesh.in-111111?style=flat-square&logo=googlechrome&logoColor=white" alt="Website"></a>
<a href="https://linkedin.com/in/tanisheesh"><img src="https://img.shields.io/badge/LinkedIn-tanisheesh-0A66C2?style=flat-square" alt="LinkedIn"></a>
<a href="https://github.com/tanisheesh"><img src="https://img.shields.io/badge/GitHub-tanisheesh-181717?style=flat-square&logo=github&logoColor=white" alt="GitHub"></a>
<a href="mailto:hi@tanisheesh.in"><img src="https://img.shields.io/badge/Email-hi%40tanisheesh.in-EA4335?style=flat-square&logo=gmail&logoColor=white" alt="Email"></a>

</div>
