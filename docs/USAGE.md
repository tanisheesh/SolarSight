# Using SolarSight

## 1. Website

Nothing has to be installed: [solarsight.tanisheesh.in/app](https://solarsight.tanisheesh.in/app).

1. **New area.** Search for a place or type its coordinates. Move the map until the dashed line surrounds the roofs,
   set the width and height, and start the analysis.
2. **Look around.** Each view has its own address, for example `/app#shade`. The filter in "Roofs" and the assumptions
   count in all views.
3. **Take it along.** "Report" has every file, and most views have a CSV of what they show. "Copy link" gives an address
   that analyses the same area again. "Open a file" shows a saved `analysis.json` without a new analysis.

To compare the estimates with real systems, "Check" reads a CSV file in the browser:

| Column | Content |
|---|---|
| `id`, or `latitude` and `longitude` | Which roof |
| `kwh_per_kw` | Energy of one installed kilowatt in a year |
| `annual_kwh`, instead of `kwh_per_kw` | Energy of the roof in a year, if panels cover its whole usable part |

---

## 2. Command line

Install it as described in [SETUP.md](SETUP.md), then:

```bash
uv run solarsight run --bbox 80.04,12.82,80.05,12.826 --out runs/my-area
```

The four numbers are west, south, east and north in degrees. The folder then holds the results in every format.

| Option | Default | Meaning |
|---|---|---|
| `--bbox W,S,E,N` | required | The area, at most 1 km² |
| `--out DIR` | required | Folder for the results |
| `--formats ...` | all | Any of `csv geojson kml json xlsx png pdf` |
| `--title TEXT` | from the folder | Name of the area in the report |
| `--usable-fraction N` | 0.7 | Part of a roof that can hold panels, 0 to 1 |
| `--tilt N` | from the latitude | Tilt of the panels in degrees |
| `--year N` | the last full year | Year of the weather and the satellite images, from 2019 |
| `--cost-per-kw N` | 50000 | Rupees per installed kilowatt |
| `--tariff N` | 8 | Rupees per kilowatt-hour saved |

If west is negative, write `--bbox=-3.71,40.41,-3.70,40.42`, with an equals sign.

`uv run solarsight study` repeats the study in [PROTOCOL.md](PROTOCOL.md) and writes `results/`.

---

## 3. API

Base address `https://solarsight.tanisheesh.in`. No key is needed. The full description is at
[/api-docs](https://solarsight.tanisheesh.in/api-docs) and as JSON at `/api/openapi.json`.

| Request | Inputs | Answer |
|---|---|---|
| `GET /api/analyze` | `west`, `south`, `east`, `north`. Optional: `usable_fraction` (0.1 to 1), `tilt` (0 to 60), `year` (from 2019) | The analysis, with the roofs as GeoJSON |
| `GET /api/land` | The same corners, up to 100 km². Optional: `tilt`, `year` | Sunlight, land cover and the area that is not steep |
| `GET /api/places` | `q`, 2 to 120 characters | Places with that name |
| `GET /api/health` | none | 200 when everything is set up, otherwise 503 |

```bash
curl "https://solarsight.tanisheesh.in/api/analyze?west=80.04&south=12.82&east=80.05&north=12.826"
```

An answer, shortened:

```json
{
  "area_km2": 0.724,
  "totals": { "buildings": 438, "capacity_kw": 22684.9, "annual_kwh": 34492780.0 },
  "warnings": [],
  "buildings": { "type": "FeatureCollection", "features": ["..."] }
}
```

---

## 4. Errors and limits

Errors have the form `{"error": "..."}`.

| Status | Reason |
|---|---|
| 400 | An input is missing or wrong, or the area is too large (1 km² for roofs, 100 km² for land) |
| 404 | No building was found in the area |
| 429 | More than 20 analyses or 100 searches in an hour. `Retry-After` says how long to wait |
| 502 | A data source did not answer. Try again in a few minutes |

If only some sources fail, the answer is still 200 and `warnings` names what is missing. The command line exits with 1
on an error in the data and with 2 on a wrong option.

---

<div align="center">

<h3>Tanish Poddar</h3>

<a href="https://tanisheesh.in"><img src="https://img.shields.io/badge/Website-tanisheesh.in-111111?style=flat-square&logo=googlechrome&logoColor=white" alt="Website"></a>
<a href="https://linkedin.com/in/tanisheesh"><img src="https://img.shields.io/badge/LinkedIn-tanisheesh-0A66C2?style=flat-square" alt="LinkedIn"></a>
<a href="https://github.com/tanisheesh"><img src="https://img.shields.io/badge/GitHub-tanisheesh-181717?style=flat-square&logo=github&logoColor=white" alt="GitHub"></a>
<a href="mailto:hi@tanisheesh.in"><img src="https://img.shields.io/badge/Email-hi%40tanisheesh.in-EA4335?style=flat-square&logo=gmail&logoColor=white" alt="Email"></a>

</div>
