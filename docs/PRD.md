# SolarSight — Product Requirements Document

| Field | Value |
|---|---|
| **Status** | Research project with a public website |
| **Owner** | Tanish Poddar |
| **Live URL** | [https://solarsight.tanisheesh.in](https://solarsight.tanisheesh.in) |
| **One-liner** | Ranks the rooftops of a neighbourhood by the solar energy they can produce, from open satellite and map data |

---

## 1. Problem

Someone who plans solar panels for a campus, a housing society or a ward first needs to know which roofs are worth a
visit. The data for that is open, but it is spread over satellites, maps and weather services, and each has its own
format.

| | Without SolarSight | With SolarSight |
|---|---|---|
| Data | Five data sets with their own formats: OpenStreetMap, Open Buildings, building heights, Sentinel-2, NASA POWER | One request with four corners |
| Time for one area | Set up each source, then write a script or use a GIS program | 10 to 20 seconds |
| Roofs in the example area | 47 in OpenStreetMap, including 150 m around it | 438 ranked, from two joined maps |
| Account | One for Earth Engine | None |

---

## 2. Goals

1. Give a ranked list of roofs for any area up to 1 km², with energy, size, shade and cost.
2. Show where each number comes from, and say so when a source is missing.
3. Check the energy model against an independent one, with a rule that is fixed before the comparison.
4. Let people look at every part of an analysis on its own, and download it.
5. Work in a browser on a phone and on a computer, without an account.

---

## 3. Non-goals

- **Replacing a site visit.** Roof strength, slope and access are not in the data.
- **Live output of real systems.**
- **Offers or contacts of installers.**
- **Accounts.** An analysis is kept as a link or a file by the person who made it.

---

## 4. Users

- Planners of a campus, housing society or municipality who choose roofs for a first visit.
- Students and researchers who need roof data with a documented method.
- Owners who want a first estimate for one building.

---

## 5. Stories and acceptance criteria

**See an example**
- **Given** the workspace, **when** it opens, **then** the saved area is shown with its total, map and ranking.

**Analyse another area**
- **Given** a place name, **when** I search for it and start the analysis, **then** its roofs are ranked, or I am told
  why not.
- **Given** a running analysis, **when** I cancel it, **then** the old area stays.

**Look at one roof**
- **Given** a map or a list, **when** I choose a roof, **then** I see its energy, size, shade, cost and payback.

**Change the assumptions**
- **Given** an analysis, **when** I change the price or the usable part of the roofs, **then** all totals follow at once.

**Take the data along**
- **Given** an analysis, **when** I download it, **then** I get every part alone or all as a ZIP, in formats that open
  in other tools.
- **Given** a saved `analysis.json` or a copied link, **when** I open it, **then** the same area is shown again.

**Plan with a budget**
- **Given** an amount in rupees, **when** I choose an order, **then** I see which roofs fit, what they cost and in which
  month each is done.

**Understand the shade**
- **Given** a shaded roof, **when** I choose it, **then** I see which buildings cause it, their direction and the months.

**Look at open land**
- **Given** an area up to 100 km², **when** I analyse it, **then** I see its land cover, the part that is not steep, and
  the energy of panels on the ground that I tick.

**Check the estimates**
- **Given** a CSV file with measured energy, **when** I choose it, **then** I see the differences, and the file stays in
  my browser.

---

## 6. Edge cases

| Scenario | Behaviour |
|---|---|
| Area larger than 1 km² | Refused with its size and the limit |
| No buildings | A message that suggests another place |
| One source does not answer | A result with a visible warning, never cached |
| Both building maps do not answer | An error, not an empty result |
| More than 2,500 roofs | The largest are shown, with a warning |
| Roof too small for a panel | Left out and counted |
| A wrong file in "Check" or "Open a file" | A message that names what is missing. The open analysis stays |
| Building without a height | Kept. Its missing height is shown and it throws no shadow |

---

## 7. Functional requirements

| Area | Requirement |
|---|---|
| Input | Four corners between 60° south and 66° north, up to 1 km² for roofs and 100 km² for land. Usable part of a roof 10% to 100%, tilt 0° to 60°, weather year from 2019 |
| Roofs | Buildings from both maps, each counted once. A building belongs to the area when its centre is inside |
| Energy | Yearly and monthly energy, shade loss, panels and capacity for each roof |
| Money | Cost, savings, payback and balance per year, which follow the assumptions that the visitor sets |
| Land | Land cover, area with a slope up to 5°, and the energy, cost and payback of panels on it |
| Output | CSV, Excel, GeoJSON, KML, JSON, a picture of the map, a ZIP of all files and a printed report. The command line writes the same kinds of files |
| Screens | Loading, empty, error and finished state for every view that loads data |

---

## 8. Quality limits

| Topic | Limit | Checked by |
|---|---|---|
| Time | An analysis ends within 120 seconds. Measured: 10 to 15 seconds for areas with 438 to 1,616 roofs | Live requests |
| Model | Mean difference to the Global Solar Atlas below 10%, no place above 20% | `solarsight study` |
| Accessibility | WCAG 2.1 AA, no axe violations, usable at 375 px and 1280 px | Playwright |
| Security | Every input has a range, no secret in an answer or in the browser | API tests, CodeQL, Gitleaks |
| Misuse | 20 analyses and 100 searches per visitor and hour | API tests |

---

## 9. Quotas and cost

SolarSight runs on free plans.

| Service | Free limit | What one analysis uses |
|---|---|---|
| Vercel function | 120 seconds per call (set here), 4.5 MB per answer | 10 to 15 seconds, about 0.75 KB per roof. The limit of 2,500 roofs stays near 1.9 MB |
| Google Earth Engine | [150 EECU-hours a month](https://developers.google.com/earth-engine/guides/noncommercial_tiers) in the Community tier. Above it, requests become slower and are not cut off | Four reads at the same time. The compute time has not been measured |
| OpenStreetMap | Shared public servers with a [usage policy](https://operations.osmfoundation.org/policies/nominatim/) | One building request. One place request per search |
| Photon | Shared public server, [fair use](https://photon.komoot.io) | At most two requests, only when OpenStreetMap finds no place |
| NASA POWER | No key | Two requests |

A finished answer stays in the cache for a day, so a repeated area costs nothing.

---

## 10. Success

| Question | Target | Result on 2026-12-27 |
|---|---|---|
| Does the energy model agree with an independent one? | Below 10% on average | 3.7% |
| Does the ranking answer in reasonable time? | Below 30 seconds | 10 to 15 seconds |
| Do all checks pass? | All | CI, CodeQL and Gitleaks pass on `main` |

---

## 11. Risks

| Risk | What limits it |
|---|---|
| A public data source is down | Two building maps, two tries per request, and a visible warning |
| Someone takes an estimate for a measurement | The word "estimate", a note on every view, and [the limits](RESULTS.md) of the study |
| Vercel Services is in beta | The API is a normal FastAPI app and can run on any Python host |
| No comparison with real solar systems yet | Stated on the website and in the results. It is the next step |

---

<div align="center">

<h3>Tanish Poddar</h3>

<a href="https://tanisheesh.in"><img src="https://img.shields.io/badge/Website-tanisheesh.in-111111?style=flat-square&logo=googlechrome&logoColor=white" alt="Website"></a>
<a href="https://linkedin.com/in/tanisheesh"><img src="https://img.shields.io/badge/LinkedIn-tanisheesh-0A66C2?style=flat-square" alt="LinkedIn"></a>
<a href="https://github.com/tanisheesh"><img src="https://img.shields.io/badge/GitHub-tanisheesh-181717?style=flat-square&logo=github&logoColor=white" alt="GitHub"></a>
<a href="mailto:hi@tanisheesh.in"><img src="https://img.shields.io/badge/Email-hi%40tanisheesh.in-EA4335?style=flat-square&logo=gmail&logoColor=white" alt="Email"></a>

</div>
