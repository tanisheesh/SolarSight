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

---

## 2. Goals

1. Give a ranked list of roofs for any area up to 1 km², with energy, size, shade and cost.
2. Show where each number comes from, and say so when a source is missing.
3. Check the energy model against an independent one, with a rule that is fixed before the comparison.
4. Work in a browser on a phone and on a computer, without an account.

---

## 3. Non-goals

- **Replacing a site visit.** Roof strength, slope and access are not in the data.
- **Live output of real systems.**
- **Offers or contacts of installers.**
- **Accounts and saved projects.**

---

## 4. Users

- Planners of a campus, housing society or municipality who choose roofs for a first visit.
- Students and researchers who need roof data with a documented method.
- Owners who want a first estimate for one building.

---

## 5. Stories and acceptance criteria

**See an example**
- **Given** the home page, **when** it opens, **then** the saved area is shown with its total, map and ranking.

**Analyse another area**
- **Given** a place name, **when** I search for it and start the analysis, **then** its roofs are ranked, or I am told
  why not.
- **Given** a running analysis, **when** I cancel it, **then** the old area stays.

**Look at one roof**
- **Given** a map or a list, **when** I choose a roof, **then** I see its energy, size, shade, cost and payback.

**Change the assumptions**
- **Given** an analysis, **when** I change the price or the usable part of the roofs, **then** all totals follow at once.

**Take the data along**
- **Given** an analysis, **when** I download it, **then** I get CSV, GeoJSON or KML that opens in other tools.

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
| Building without a height | Kept. Its missing height is shown and it throws no shadow |

---

<div align="center">

<h3>Tanish Poddar</h3>

<a href="https://tanisheesh.in"><img src="https://img.shields.io/badge/Website-tanisheesh.in-111111?style=flat-square&logo=googlechrome&logoColor=white" alt="Website"></a>
<a href="https://linkedin.com/in/tanisheesh"><img src="https://img.shields.io/badge/LinkedIn-tanisheesh-0A66C2?style=flat-square" alt="LinkedIn"></a>
<a href="https://github.com/tanisheesh"><img src="https://img.shields.io/badge/GitHub-tanisheesh-181717?style=flat-square&logo=github&logoColor=white" alt="GitHub"></a>
<a href="mailto:hi@tanisheesh.in"><img src="https://img.shields.io/badge/Email-hi%40tanisheesh.in-EA4335?style=flat-square&logo=gmail&logoColor=white" alt="Email"></a>

</div>
