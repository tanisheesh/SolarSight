# SolarSight — Architecture

How one analysis runs and where the code lives. For the measured results, see [RESULTS.md](RESULTS.md). For the
reasons behind the choices, see [DECISIONS.md](DECISIONS.md).

---

## 1. Stack

| Layer | Technology | Notes |
|---|---|---|
| Model | Python 3.12, pvlib, Shapely, GeoPandas, NumPy | One package, `src/solarsight` |
| Satellite data | Google Earth Engine | Open Buildings footprints and heights, Sentinel-2 clouds and greenness, MODIS temperature, ESA WorldCover, Copernicus DEM |
| Map data | OpenStreetMap | Buildings through Overpass, place names through Nominatim, then Photon for similar names |
| Sunlight and weather | NASA POWER | Hours of the last full year, months since 2001 |
| API | FastAPI | Four routes, no database |
| Website | Next.js, TypeScript, Tailwind CSS, MapLibre GL | In `web/`. Map tiles from OpenFreeMap |
| Hosting | Vercel | Website and API in one project |
| Checks | pytest, mypy, ruff, Vitest, Playwright, axe-core | GitHub Actions |

---

## 2. One analysis

```mermaid
flowchart LR
  A[Area] --> B[OpenStreetMap roofs]
  A --> C[Open Buildings roofs]
  A --> D[Building heights]
  A --> E[Sentinel-2 clouds]
  A --> F[NASA POWER sunlight]
  B --> G[One list of roofs]
  C --> G
  G --> H[Shade per roof]
  D --> H
  F --> I[Energy of 1 kW]
  I --> H
  H --> J[Energy per roof]
  E --> K[Published score]
  J --> L[Ranking, map, exports]
  K --> L
```

1. **Read.** All sources are asked at the same time. The area is widened by 150 m, because a building outside it can
   still shade a roof inside.
2. **Merge roofs.** The two building maps lie a few metres apart. The shift is measured and removed, then every
   OpenStreetMap building is kept and Open Buildings adds the ones that are missing.
3. **Sunlight.** The hours of the last full year are scaled so that each month has its mean since 2001. The Erbs model
   splits them into direct and diffuse light, and the Hay-Davies model turns them onto the tilted panel.
4. **Energy of one kilowatt.** Cell temperature (SAPM), then PVWatts with 11.3% system loss and a 96% inverter.
5. **Shade.** From points on each roof, the height of the skyline is measured in 72 directions. Direct light below it
   and the hidden part of the sky are lost. The model keeps which building forms the skyline, so it can name the
   causes and the loss of each month.
6. **Panels.** Usable area × row density ÷ panel size. The row density leaves room between rows, so that they do not
   shade each other from 10 to 14 h in midwinter.
7. **Rank** by yearly energy. The score of the ISJEM article is reported next to it.

**Open land** uses steps 3 and 4, and reads what covers the ground and where its slope is at most 5°. The browser
turns the ground that a visitor ticks into panels, energy and cost.

The ground temperature from MODIS and the clouds per month are shown for comparison. They do not change the energy.

---

## 3. When a source fails

| Source | Without it |
|---|---|
| Earth Engine | Only OpenStreetMap roofs, no measured heights, no cloud data. The answer says so |
| OpenStreetMap | Only Open Buildings roofs. The answer says so |
| Both building maps | An error. An empty answer would wrongly say that there are no buildings |
| NASA POWER | An error, because there is no energy without sunlight |

An answer with a warning is never cached. No value is invented to fill a gap.

---

## 4. Code

```text
src/solarsight/
├── sources/      one module per data source, and the shared HTTP client
├── buildings.py  merges the two building maps
├── solar.py      sunlight, temperature and the energy of one kilowatt
├── shading.py    skyline and lost light per roof
├── money.py      cost, savings and payback
├── scoring.py    the score of the ISJEM article
├── pipeline.py   runs all of the above for one area
├── land.py       the same sunlight model for open land
├── answer.py     rounded summaries and the roofs as GeoJSON
├── saved_sources.py  answers of the data sources on disk, for the study
├── study.py      the study in docs/PROTOCOL.md
├── exports/      CSV, GeoJSON, KML, Excel, PNG and PDF
├── api/          FastAPI routes and the hourly limit
└── cli.py        `solarsight run` and `solarsight study`
web/src/
├── app/          pages and metadata routes
├── components/   ui/ (plain parts) and features/ (workspace with one file per view)
├── data/         results of the study and the article
└── lib/          estimates, statistics, plans and files, all without React
results/          the saved study, which the website shows
```

---

## 5. Website and API

`vercel.json` defines two services in one project. `/api/*` goes to FastAPI, everything else to Next.js, so the browser
only talks to one address.

```mermaid
sequenceDiagram
  participant V as Visitor
  participant C as Vercel cache
  participant A as FastAPI
  participant S as Data sources
  V->>C: GET /api/analyze with four corners
  alt answer of the last day
    C-->>V: saved analysis
  else new area
    C->>A: request
    A->>A: check ranges, size and hourly limit
    A->>S: five reads at the same time
    S-->>A: roofs, heights, clouds, sunlight
    A->>A: merge, shade, energy, rank
    A-->>C: analysis, kept for a day only without warnings
    C-->>V: analysis
  end
```

| Route | Limit per visitor and hour | Cache | Answers |
|---|---|---|---|
| `GET /api/analyze` | 20 | One day, none with a warning | 200, 400, 404, 429, 502 |
| `GET /api/land` | Counted together with `/api/analyze` | One day, none with a warning | 200, 400, 429, 502 |
| `GET /api/places` | 100 | One day | 200, 400, 429, 502 |
| `GET /api/health` | none | Never | 200, 503 |

Inputs and examples are in [USAGE.md](USAGE.md).

- **First view.** The home page is plain text with a picture. The workspace at `/app` opens the saved analysis of
  Kattankulathur, so it needs no API call.
- **Views.** All of them read the same analysis, filter and assumptions. The part of the address after `#` says which
  one is open.
- **Assumptions and files.** Prices, filters and downloads are worked out in the browser and never cause a new analysis.
  Files that a visitor opens are not sent anywhere.
- **State.** There is no database. The only memory is the CDN cache, the sign-in to Earth Engine and the counter of the
  hourly limit.

---

## 6. Security

| Risk | Control |
|---|---|
| Wrong or very large input | Every parameter has a range in FastAPI, and the area is limited before any source is asked |
| Requests to addresses of a visitor | Not possible. The addresses of all sources are fixed in the code |
| A leaked Earth Engine key | Encrypted variable on Vercel, read only on the server. Errors name the source and the kind of failure, never the original text |
| Misuse of the free quotas | The hourly limit. It is counted per server instance, so it slows misuse down but is not an exact quota |
| Scripts from elsewhere | Content security policy in `web/next.config.ts`, the other headers in `vercel.json` |
| Vulnerable packages | Renovate, Dependency Review, CodeQL and Gitleaks on GitHub |

---

## 7. Limits of this design

| Limit | Today | What breaks first | Next step |
|---|---|---|---|
| Area | 1 km² | Earth Engine returns at most 5,000 footprints per read | Split the area into tiles |
| Roofs per answer | 2,500, about 1.9 MB | Vercel stops at 4.5 MB per answer | Send the map as vector tiles |
| Time | 120 seconds, 10 to 15 used | Slow public servers for OpenStreetMap | Save building maps ahead of time |
| Visitors | No fixed number | The shared quota of Earth Engine, then the public OpenStreetMap servers | A common store for the limit, own copies of the maps |

---

<div align="center">

<h3>Tanish Poddar</h3>

<a href="https://tanisheesh.in"><img src="https://img.shields.io/badge/Website-tanisheesh.in-111111?style=flat-square&logo=googlechrome&logoColor=white" alt="Website"></a>
<a href="https://linkedin.com/in/tanisheesh"><img src="https://img.shields.io/badge/LinkedIn-tanisheesh-0A66C2?style=flat-square" alt="LinkedIn"></a>
<a href="https://github.com/tanisheesh"><img src="https://img.shields.io/badge/GitHub-tanisheesh-181717?style=flat-square&logo=github&logoColor=white" alt="GitHub"></a>
<a href="mailto:hi@tanisheesh.in"><img src="https://img.shields.io/badge/Email-hi%40tanisheesh.in-EA4335?style=flat-square&logo=gmail&logoColor=white" alt="Email"></a>

</div>
