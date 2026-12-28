# Changelog

All notable changes to **SolarSight** are documented here.

This format is based on [Keep a Changelog](https://keepachangelog.com), and versions have two numbers, such as 1.0 and 1.1.

---

## [Unreleased]

### Added

- The DOI of the archived code in the citation files and on the website
- A demo video and links to the posts on the home page and in the README
- A preprint on the method and the checks of this version, with its own page and [DOI](https://doi.org/10.5281/zenodo.25716608)

---

## [1.0] — 2026-12-28

The version after the [ISJEM article](https://doi.org/10.55041/ISJEM08720). The code of the article is in the git tag
[`paper-isjem-2026`](https://github.com/tanisheesh/SolarSight/tree/paper-isjem-2026).

### Added

- A website with a home page and a workspace with nine views: map, roofs, shade, charts, sunlight, budget, open land,
  check and report
- Downloads of every part as CSV, Excel, GeoJSON, KML, JSON and PNG, all together as a ZIP, and a report to print
- The causes, directions and months of the shade on each roof
- An analysis of open land up to 100 km² with land cover and slope
- A comparison with measured energy from a CSV file, which stays in the browser
- A choice of the weather year, links that open an area again, and saved analyses that can be opened
- An API with `/api/analyze`, `/api/land`, `/api/places` and `/api/health`
- A command line with `solarsight run` and `solarsight study`, with Excel, PNG and PDF output
- Roofs from Google Open Buildings next to OpenStreetMap, with a correction of the shift between the two
- Shade from the heights of the surrounding buildings
- A study with a protocol, against the Global Solar Atlas at 12 places and for four areas in India
- Shade is marked as unknown for a roof without height data, and the study gives the ranking for roofs with a height alone
- A place search that also finds similar spellings
- The ORCID of both authors in the citation files and on the paper page
- Tests for the model, the data sources, the API and the website

### Changed

- The energy model is new. It uses hourly sunlight from NASA POWER, the tilt and temperature of the panels and the space
  between rows, so its numbers differ from those of the earlier version
- Roofs are ranked by yearly energy. The score of the article is shown next to it

### Removed

- The Streamlit app

---

<div align="center">

<h3>Tanish Poddar</h3>

<a href="https://tanisheesh.in"><img src="https://img.shields.io/badge/Website-tanisheesh.in-111111?style=flat-square&logo=googlechrome&logoColor=white" alt="Website"></a>
<a href="https://linkedin.com/in/tanisheesh"><img src="https://img.shields.io/badge/LinkedIn-tanisheesh-0A66C2?style=flat-square" alt="LinkedIn"></a>
<a href="https://github.com/tanisheesh"><img src="https://img.shields.io/badge/GitHub-tanisheesh-181717?style=flat-square&logo=github&logoColor=white" alt="GitHub"></a>
<a href="mailto:hi@tanisheesh.in"><img src="https://img.shields.io/badge/Email-hi%40tanisheesh.in-EA4335?style=flat-square&logo=gmail&logoColor=white" alt="Email"></a>

</div>
