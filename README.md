<p align="center">
  <img src="docs/assets/logo.svg" width="64" height="64" alt="SolarSight logo">
</p>

<h1 align="center">SolarSight</h1>

<p align="center">
  <strong>Find the rooftops of a neighbourhood that can produce the most solar energy</strong>
</p>

<p align="center">
  <a href="https://solarsight.tanisheesh.in"><strong>Live site</strong></a> ·
  <a href="docs/RESULTS.md">Results</a> ·
  <a href="https://solarsight.tanisheesh.in/api-docs">API Docs</a> ·
  <a href="docs/USAGE.md">Usage</a> ·
  <a href="docs/ARCHITECTURE.md">Architecture</a> ·
  <a href="docs/SETUP.md">Setup</a> ·
  <a href="docs/DECISIONS.md">Decisions</a> ·
  <a href="https://solarsight.tanisheesh.in/paper">Paper</a>
</p>

<p align="center">
  <a href="https://github.com/tanisheesh/SolarSight/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/tanisheesh/SolarSight/ci.yml?branch=main&style=flat-square&logo=githubactions&logoColor=white&label=CI" alt="CI"></a>
  <a href="https://github.com/tanisheesh/SolarSight/actions/workflows/codeql.yml"><img src="https://img.shields.io/github/actions/workflow/status/tanisheesh/SolarSight/codeql.yml?branch=main&style=flat-square&logo=github&logoColor=white&label=CodeQL" alt="CodeQL"></a>
  <img src="https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white" alt="FastAPI">
  <img src="https://img.shields.io/badge/Google_Earth_Engine-4285F4?style=flat-square&logo=googleearthengine&logoColor=white" alt="Google Earth Engine">
  <img src="https://img.shields.io/badge/OpenStreetMap-7EBC6F?style=flat-square&logo=openstreetmap&logoColor=white" alt="OpenStreetMap">
  <img src="https://img.shields.io/badge/Next.js-000000?style=flat-square&logo=next.js&logoColor=white" alt="Next.js">
  <img src="https://img.shields.io/badge/TypeScript-3178C6?style=flat-square&logo=typescript&logoColor=white" alt="TypeScript">
  <img src="https://img.shields.io/badge/MapLibre-396CB2?style=flat-square&logo=maplibre&logoColor=white" alt="MapLibre">
  <img src="https://img.shields.io/badge/uv-DE5FE9?style=flat-square&logo=uv&logoColor=white" alt="uv">
  <a href="https://doi.org/10.55041/ISJEM08720"><img src="https://img.shields.io/badge/Paper-10.55041%2FISJEM08720-1F6FEB?style=flat-square" alt="Paper DOI"></a>
  <a href="https://doi.org/10.5281/zenodo.25712177"><img src="https://img.shields.io/badge/Code-10.5281%2Fzenodo.25712177-1F6FEB?style=flat-square" alt="Code DOI"></a>
  <a href="https://doi.org/10.5281/zenodo.25716608"><img src="https://img.shields.io/badge/Preprint-10.5281%2Fzenodo.25716608-1F6FEB?style=flat-square" alt="Preprint DOI"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-GPL--3.0-0F766E?style=flat-square" alt="License"></a>
  <a href="https://github.com/sponsors/tanisheesh"><img src="https://img.shields.io/badge/Sponsor-GitHub_Sponsors-EA4AAA?style=flat-square&logo=githubsponsors&logoColor=white" alt="Sponsor"></a>
  <a href="https://buymeacoffee.com/tanisheesh"><img src="https://img.shields.io/badge/Buy_Me_a_Coffee-FFDD00?style=flat-square&logo=buymeacoffee&logoColor=black" alt="Buy Me a Coffee"></a>
  <img src="https://komarev.com/ghpvc/?username=tanisheesh-solarsight&style=flat-square&color=06b6d4&label=views" alt="Views">
</p>

---

## What is SolarSight?

Choose an area of up to 1 km². SolarSight finds its roofs in two open building maps, models the sunlight, heat and
shade on each of them, and ranks them by the energy they can produce in a year. It is for people who plan solar
panels for a campus, a housing society or a ward and want to know which roofs to visit first.

> **Live site →** [https://solarsight.tanisheesh.in](https://solarsight.tanisheesh.in). The [tool](https://solarsight.tanisheesh.in/app) opens with a finished example and can analyse other places.

<p align="center">
  <img src="results/kattankulathur/map.png" width="680" alt="Map of Kattankulathur near Chennai with 438 roofs, coloured by the energy each can produce in a year. The largest buildings produce the most.">
</p>

> [!IMPORTANT]
> The numbers are estimates from a model. Trees, water tanks and the condition of a roof are not in the data, so a
> site visit has to follow.

---

## Demo

<p align="center">
  <a href="https://solarsight.tanisheesh.in/solarsight-demo.mp4"><img src="web/public/solarsight-demo.jpg" width="680" alt="First picture of the demo video. A click plays the video of 25 seconds."></a>
</p>

---

## Posts about this project

<p align="center">
  <a href="https://dev.to/tanisheesh/solarsight-from-our-paper-on-rooftop-solar-to-a-free-tool-32im"><img src="https://img.shields.io/badge/DEV-0A0A0A?style=flat-square&logo=devdotto&logoColor=white" alt="DEV"></a>
  <a href="https://www.linkedin.com/feed/update/urn:li:share:7543290768669728769"><img src="https://img.shields.io/badge/LinkedIn-0A66C2?style=flat-square" alt="LinkedIn"></a>
  <a href="https://x.com/tanisheeshh/status/2137548765481623833"><img src="https://img.shields.io/badge/X-000000?style=flat-square&logo=x&logoColor=white" alt="X"></a>
  <a href="https://www.threads.com/@tanisheesh/post/Dhff2Y-ET4I"><img src="https://img.shields.io/badge/Threads-000000?style=flat-square&logo=threads&logoColor=white" alt="Threads"></a>
  <a href="https://bsky.app/profile/tanisheesh.bsky.social/post/3n5q4zoqqht2g"><img src="https://img.shields.io/badge/Bluesky-0285FF?style=flat-square&logo=bluesky&logoColor=white" alt="Bluesky"></a>
  <a href="https://mastodon.social/@tanisheesh/117863916314837335"><img src="https://img.shields.io/badge/Mastodon-6364FF?style=flat-square&logo=mastodon&logoColor=white" alt="Mastodon"></a>
</p>

---

## What you get

| View | What it shows |
|---|---|
| Map | Every roof, coloured by energy, shade, height, clouds, payback and more |
| Roofs | A list to search, filter and sort, with up to four roofs side by side |
| Shade | Which buildings take light from a roof, from where, and in which months |
| Charts | How the roofs are spread, with statistics of every number |
| Sunlight | Sunlight, temperature and clouds by month, and the sunlight of each year since 2001 |
| Budget | Cost, payback and balance over the years, and the roofs that fit into a budget |
| Open land | For up to 100 km²: how much ground is free and not steep, and what a solar park would make |
| Check | Your own measured energy next to the estimates |
| Report | Every file alone or all as a ZIP, and a report to print or save as PDF |

- **Your own assumptions:** price, tariff, usable part of a roof and more change every number at once.
- **Downloads** as CSV, Excel, GeoJSON, KML, JSON and PNG. A saved analysis can be opened again.
- **A link** that opens the same area for someone else.
- **Honest gaps:** if a data source does not answer, the result says what is missing.

---

## By the numbers

| Question | Result |
|---|---|
| Does the energy model agree with the Global Solar Atlas? | 3.7% mean absolute difference at 12 places, 9.7% at most |
| How much can the example area produce? | 34.5 GWh a year from 438 roofs, if every usable roof were covered |
| Do two building maps match? | They lie 4 to 7 m apart. SolarSight measures the shift and removes it |
| What matters most? | The usable part of a roof: 50% or 80% instead of 70% changes the total by −29% or +14% |

The questions and rules were written down [before the study](docs/PROTOCOL.md). All tables are in
[RESULTS.md](docs/RESULTS.md).

---

## Stack

| Layer | Tech |
|---|---|
| Energy model | Python · pvlib · Shapely · GeoPandas |
| Data | Google Earth Engine (Open Buildings, Sentinel-2, MODIS, ESA WorldCover, Copernicus DEM) · OpenStreetMap · NASA POWER |
| API | FastAPI |
| Website (`web/`) | Next.js · TypeScript · Tailwind CSS · MapLibre GL · OpenFreeMap |
| Hosting | Vercel |
| Quality | pytest · mypy · ruff · Vitest · Playwright · axe-core · GitHub Actions |

---

## Engineering Decisions

**Why rank by energy and not by the score of the paper?**
The score describes the sunlight and clouds of a place. While building further, we saw that both are nearly the same for
roofs that stand next to each other. Energy also includes size and shade. The score is still shown for comparison.

**Why two building maps?**
OpenStreetMap has names but misses many buildings in India. Google Open Buildings has more, but lies a few metres away.
Together they cover more, and the shift between them is measured so that no building counts twice.

**Why no database?**
Every answer can be computed again from open data. Vercel keeps a finished one for a day.

**What would you improve next?**
Roof slopes and trees from laser scans, and a comparison with the output of real systems.

---

## Citation

```bibtex
@article{solarsight_isjem_2026,
  author  = {Maurya, Palak and Poddar, Tanish and {Vijayakumaran C}},
  title   = {SolarSight- Solar Energy Potential Mapping using Satellite Imagery and Geospatial Analysis},
  journal = {International Scientific Journal of Engineering and Management},
  volume  = {05},
  number  = {10},
  year    = {2026},
  doi     = {10.55041/ISJEM08720}
}
```

The method and the checks of this version are in a [preprint](https://doi.org/10.5281/zenodo.25716608):

```bibtex
@misc{solarsight_preprint_2026,
  author    = {Poddar, Tanish and Maurya, Palak},
  title     = {Ranking the rooftops of a neighbourhood by solar energy with open data: five checks of the inputs},
  year      = {2026},
  publisher = {Zenodo},
  doi       = {10.5281/zenodo.25716608},
  note      = {Preprint}
}
```

To cite the code of this version, use [10.5281/zenodo.25712177](https://doi.org/10.5281/zenodo.25712177).
The code of the article is in the tag [`paper-isjem-2026`](https://github.com/tanisheesh/SolarSight/tree/paper-isjem-2026).
The energy model has been new since then, so the numbers here differ from those in the article.

---

## Docs

| Document | Description |
|---|---|
| [Results](docs/RESULTS.md) | Tables and figures of the study, limits, data licences |
| [Protocol](docs/PROTOCOL.md) | Questions and rules fixed before the study |
| [Usage](docs/USAGE.md) | Command line and API |
| [Setup](docs/SETUP.md) | Installation, Earth Engine key, checks |
| [Architecture](docs/ARCHITECTURE.md) | How an analysis runs and where the code lives |
| [Decisions](docs/DECISIONS.md) | Choices, tradeoffs and what would change them |
| [PRD](docs/PRD.md) | Requirements and edge cases |
| [Deploy](docs/DEPLOY.md) | Hosting, variables, rollback |
| [Contributing](CONTRIBUTING.md) | Workflow and commit style |
| [Changelog](CHANGELOG.md) | What changed |
| [Accessibility](ACCESSIBILITY.md) | Accessibility of the website |
| [Security](SECURITY.md) | How to report a problem |

---

<div align="center">

<h3>Tanish Poddar</h3>

<a href="https://tanisheesh.in"><img src="https://img.shields.io/badge/Website-tanisheesh.in-111111?style=flat-square&logo=googlechrome&logoColor=white" alt="Website"></a>
<a href="https://linkedin.com/in/tanisheesh"><img src="https://img.shields.io/badge/LinkedIn-tanisheesh-0A66C2?style=flat-square" alt="LinkedIn"></a>
<a href="https://github.com/tanisheesh"><img src="https://img.shields.io/badge/GitHub-tanisheesh-181717?style=flat-square&logo=github&logoColor=white" alt="GitHub"></a>
<a href="mailto:hi@tanisheesh.in"><img src="https://img.shields.io/badge/Email-hi%40tanisheesh.in-EA4335?style=flat-square&logo=gmail&logoColor=white" alt="Email"></a>

</div>
