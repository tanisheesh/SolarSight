# Engineering Decisions — SolarSight

Choices made while building the project, with the reason and what would change them. Measured numbers are in
[RESULTS.md](RESULTS.md).

---

## ADR-01 — Rank roofs by yearly energy, and keep the published score next to it

**Context:** The [ISJEM article](https://doi.org/10.55041/ISJEM08720) scores a place by sunlight (70%) and clear sky
(30%). While building further, the study showed that within one neighbourhood neither
contains what differs most between roofs, their size.

| Option | Verdict |
|---|---|
| **Rank by kWh per year, show the score as a second value** | **Chosen.** Energy is what an owner needs, and the score stays comparable with the article |
| Rank by the score | Rejected for roofs. It describes the conditions at a place, not how much one roof can produce |

**Tradeoff accepted:** The ranking follows roof size closely. That is the honest result at this scale.

**Reversal trigger:** Comparing whole cities instead of roofs. There the score is a sensible measure.

---

## ADR-02 — A physical energy model with sunlight from NASA POWER

| Option | Verdict |
|---|---|
| **Hourly sunlight, pvlib and PVWatts losses** | **Chosen.** Every step is published, and the result can be checked against another model |
| Sunlight from Sentinel-2 brightness | Rejected. The satellite sees reflected light, not the light that arrives |
| A fixed yield per kilowatt | Rejected. It hides tilt, heat and shade |

**Tradeoff accepted:** NASA POWER has cells of about 50 km or more, so all roofs of an area get the same sky. Differences between
roofs come from shade.

**Reversal trigger:** A free source with finer cells and worldwide cover.

---

## ADR-03 — Model the split into direct and diffuse light

**Context:** The direct and diffuse values of NASA POWER did not add up to its total near Chennai. About 9% was missing.

| Option | Verdict |
|---|---|
| **Use only the total, split it with the Erbs model** | **Chosen.** Nothing gets lost, and the method is standard |
| Use the three values as they come | Rejected. The energy would be too low without a visible reason |

**Reversal trigger:** Values that add up.

---

## ADR-04 — Join two building maps and move one onto the other

**Context:** OpenStreetMap misses many buildings in India. Open Buildings has more, but was drawn on other aerial images
and lies 4 to 7 m away.

| Option | Verdict |
|---|---|
| **Measure the shift, move Open Buildings, add what is missing** | **Chosen.** No building is counted twice, and the roofs fit the visible map |
| Join without moving | Rejected. Most matches were missed, so buildings appeared twice |
| Only one source | Rejected. It leaves out roofs |

**Tradeoff accepted:** One shift for the whole area. Different tiles can differ a little.

**Reversal trigger:** Areas so large that one shift does not fit.

---

## ADR-05 — Shade from building heights, not from slope maps

| Option | Verdict |
|---|---|
| **Skyline in 72 directions from outlines and heights** | **Chosen.** It is geometry that can be tested by hand |
| A surface model of 30 m | Rejected. A pixel is larger than most roofs |

**Tradeoff accepted:** Trees, water tanks and roof edges are not in the data, so real shade is higher. A building without a
known height throws no shadow.

**Reversal trigger:** Open laser scans for Indian cities.

---

## ADR-06 — A Next.js site and a Python API instead of Streamlit

| Option | Verdict |
|---|---|
| **Next.js map, FastAPI, one Vercel project** | **Chosen.** Works on a phone, has real addresses for its pages, and the model stays a normal package |
| Streamlit | Rejected. Every click runs the script again, and the page is hard to use on a phone |
| Two hosts | Rejected. Two deployments and cross-origin rules for no gain |

**Tradeoff accepted:** Vercel Services is a beta feature.

**Reversal trigger:** An analysis that needs more than 2 GB of memory or 5 minutes.

---

## ADR-07 — No database and no login

Every answer can be computed again from open data, and Vercel keeps it for a day. There is nothing to store and no
personal data to protect.

A copied link or a saved file opens an area again without an account.

**Reversal trigger:** Teams that want to work on one saved area together.

---

## ADR-08 — Leave out pyogrio

GeoPandas installs it to read and write files, which SolarSight does itself. Without it, the API fits into the 500 MB
that Vercel allows for a Python function.

**Reversal trigger:** Reading map files from users.

---

## ADR-09 — A home page to explain, a workspace to work

**Context:** Map, table, method and results were on one page. The map was small, and the page was slow on a phone.

| Option | Verdict |
|---|---|
| **`/` explains, `/app` is the tool with one view per question** | **Chosen.** The tool gets the whole screen, and the home page loads without the map library |
| Everything on one page | Rejected. Nine views do not fit below each other |
| One address per view | Rejected. Each change of view would load the page again and lose the open analysis |

**Reversal trigger:** Views that need data of their own from the server.

---

## ADR-10 — Make the files in the browser

| Option | Verdict |
|---|---|
| **CSV, Excel, GeoJSON, KML and ZIP in the browser** | **Chosen.** They hold the assumptions of the visitor and need no second analysis. One small package (`fflate`) packs them |
| Files from the API | Rejected. It would have to compute the area again for each file |

**Tradeoff accepted:** The Excel file is written by our own code, with plain cells and no charts. Its test opens it
again, and the printed report has the charts.

**Reversal trigger:** Reports that need charts inside Excel.

---

## ADR-11 — No aerial photo behind the roofs

We found no free photo that shows single roofs and whose terms clearly allow this use without a key. Sentinel-2 is too
coarse with 10 m per pixel. The map shows the outlines on a street map instead.

**Reversal trigger:** An open aerial photo of Indian cities.

---

<div align="center">

<h3>Tanish Poddar</h3>

<a href="https://tanisheesh.in"><img src="https://img.shields.io/badge/Website-tanisheesh.in-111111?style=flat-square&logo=googlechrome&logoColor=white" alt="Website"></a>
<a href="https://linkedin.com/in/tanisheesh"><img src="https://img.shields.io/badge/LinkedIn-tanisheesh-0A66C2?style=flat-square" alt="LinkedIn"></a>
<a href="https://github.com/tanisheesh"><img src="https://img.shields.io/badge/GitHub-tanisheesh-181717?style=flat-square&logo=github&logoColor=white" alt="GitHub"></a>
<a href="mailto:hi@tanisheesh.in"><img src="https://img.shields.io/badge/Email-hi%40tanisheesh.in-EA4335?style=flat-square&logo=gmail&logoColor=white" alt="Email"></a>

</div>
