# SolarSight — Results

Results of the study in [PROTOCOL.md](PROTOCOL.md), run on 2026-12-27 with the weather of 2025. The raw numbers are in
[`results/study.json`](../results/study.json), and `uv run solarsight study` repeats it.

> [!NOTE]
> These are model estimates compared with other data. There are no measurements from real solar systems here.

---

## In short

- The energy model differs from the Global Solar Atlas by 3.7% on average over 12 places. By the rule set before the study
  (below 10% on average, no place above 20%), the two agree.
- Two building maps of the same area lie 4 to 7 m apart. After moving one onto the other, up to ten times as many
  buildings can be matched.
- Inside a neighbourhood, shade changes the sunlight of 90% of the roofs by less than a third, while their size differs far
  more. The energy of a roof therefore follows its size.
- The share of the roof that can hold panels matters more than every other assumption.

---

## Q1. Does the energy model agree with an independent one?

Yearly energy of one kilowatt without shade, at the tilt the atlas calls best.

<p align="center">
  <img src="../results/yield.png" width="640" alt="Yearly energy per kilowatt of SolarSight against the Global Solar Atlas at 12 places. All points lie within 10 percent of the line of equal values.">
</p>

| Place | SolarSight (kWh) | Global Solar Atlas (kWh) | Difference | Difference in sunlight |
|---|---|---|---|---|
| Chennai | 1,559 | 1,545 | +0.9% | +0.7% |
| Delhi | 1,497 | 1,466 | +2.1% | +3.1% |
| Mumbai | 1,574 | 1,594 | −1.2% | 0.0% |
| Bengaluru | 1,611 | 1,577 | +2.1% | +2.7% |
| Kolkata | 1,373 | 1,408 | −2.5% | −1.9% |
| Jaipur | 1,677 | 1,627 | +3.0% | +3.9% |
| Guwahati | 1,375 | 1,398 | −1.7% | −1.8% |
| Leh | 1,798 | 1,902 | −5.5% | −5.0% |
| Nairobi | 1,700 | 1,549 | +9.7% | +9.3% |
| Madrid | 1,574 | 1,655 | −4.9% | −1.3% |
| Berlin | 970 | 1,071 | −9.4% | −3.0% |
| Phoenix | 1,876 | 1,895 | −1.0% | +0.2% |

Mean difference −0.7%, mean absolute difference 3.7%, largest 9.7%. In Nairobi almost all of
it comes from the sunlight data, not from the energy model.

---

## Q2. Do two building maps agree?

| Area | OpenStreetMap | Open Buildings | Shift | Matched before | Matched after | Median difference in area |
|---|---|---|---|---|---|---|
| Kattankulathur | 47 | 512 | 5 m | 16 | 21 | 7.5% |
| Bengaluru, Indiranagar | 1,518 | 1,823 | 4 m | 167 | 754 | 17.1% |
| Ahmedabad, Navrangpura | 491 | 1,202 | 6 m | 37 | 364 | 13.3% |
| Jaipur, C-Scheme | 191 | 1,082 | 7 m | 12 | 94 | 20.0% |

Counts include buildings up to 150 m outside the area. The shift was found during the study and is now part of every
analysis.

---

## Q3. Can sunlight and clouds rank the roofs of one neighbourhood?

Rank correlation with yearly energy. 1 is the same order, 0 is no relation. The score is the one of the
[ISJEM article](https://doi.org/10.55041/ISJEM08720), with a weight of 0.7 for sunlight.

| Area | Score, 0.7 | Score, 0.5 | Score, 0.9 | Roof area |
|---|---|---|---|---|
| Kattankulathur | 0.10 | 0.14 | 0.01 | 0.995 |
| Bengaluru, Indiranagar | −0.02 | −0.05 | 0.04 | 0.998 |
| Ahmedabad, Navrangpura | 0.30 | 0.31 | 0.25 | 0.997 |
| Jaipur, C-Scheme | 0.28 | 0.28 | 0.21 | 0.997 |

How much the two parts of the score differ between roofs. The range holds the middle 90% of the roofs, and sunlight is
relative to the median roof.

| Area | Sunlight | Cloudy views |
|---|---|---|
| Kattankulathur | 0.77 to 1.00 | 58% to 83% |
| Bengaluru, Indiranagar | 0.91 to 1.01 | 55% to 65% |
| Ahmedabad, Navrangpura | 0.84 to 1.02 | 42% to 66% |
| Jaipur, C-Scheme | 0.84 to 1.00 | 36% to 55% |

Roofs without a known height are counted without shade above, as in the energy. For the roofs with a height alone, the
score comes closer to the energy, but stays below the limit of 0.5 from the protocol:

| Area | Roofs with a height | Score, 0.7 | Score, 0.5 | Score, 0.9 | Sunlight |
|---|---|---|---|---|---|
| Kattankulathur | 287 | 0.27 | 0.25 | 0.28 | 0.71 to 1.02 |
| Bengaluru, Indiranagar | 1,510 | −0.01 | −0.06 | 0.07 | 0.91 to 1.01 |
| Ahmedabad, Navrangpura | 909 | 0.39 | 0.37 | 0.41 | 0.83 to 1.02 |
| Jaipur, C-Scheme | 580 | 0.39 | 0.33 | 0.44 | 0.81 to 1.01 |

The energy is computed from the area, so its close relation to the area is a property of the model and not a measurement.
The score describes the conditions at a place. To choose between roofs that stand next to each other, the size and the
shade of each roof are needed too, so SolarSight ranks by energy and shows the score beside it.

---

## Q4. Are bright roofs counted as clouds?

| Area | Roofs | Correlation with brightness | Cloudy views on roofs | Cloudy views around them |
|---|---|---|---|---|
| Kattankulathur | 147 | −0.15 | 66.3% | 66.3% |
| Bengaluru, Indiranagar | 450 | −0.46 | 60.2% | 61.4% |
| Ahmedabad, Navrangpura | 410 | −0.70 | 52.3% | 56.2% |
| Jaipur, C-Scheme | 240 | −0.54 | 42.9% | 46.4% |

No. Brighter roofs are counted as cloudy less often, and roofs are not cloudier than the ground around them.

---

## Q5. Which assumption matters most?

Change of the yearly energy of Kattankulathur when one assumption takes its low and its high value.

| Assumption | Change |
|---|---|
| Usable part of the roof 0.5 / 0.8 | −28.7% / +14.3% |
| System loss 0.16 / 0.08 | −5.3% / +3.7% |
| Tilt 5 / 20 degrees | +7.9% / −5.6% |
| Heights 25% lower / higher | +1.0% / −0.9% |

A flatter panel makes a little less energy, but the rows can stand closer together, so the roof makes more.

---

## The four areas

| Area | Roofs | Roof area (m²) | Capacity (MW) | Energy (GWh per year) | kWh per kW | Lost to shade | Without height |
|---|---|---|---|---|---|---|---|
| Kattankulathur | 438 | 183,101 | 22.7 | 34.5 | 1,560 | 2.5% | 151 |
| Bengaluru, Indiranagar | 1,616 | 269,930 | 33.2 | 52.5 | 1,611 | 2.0% | 106 |
| Ahmedabad, Navrangpura | 1,010 | 202,940 | 21.6 | 34.9 | 1,665 | 3.0% | 101 |
| Jaipur, C-Scheme | 743 | 183,226 | 18.7 | 30.7 | 1,667 | 1.6% | 163 |

If every usable roof were covered. The saved analysis of Kattankulathur is in
[`results/kattankulathur/`](../results/kattankulathur).

---

## What the numbers do not show

- **Real shade.** Trees, water tanks, stairs and roof edges are missing in the data, so real losses are higher.
- **Roof condition.** Slope, strength and access need a site visit.
- **Small differences in sunlight.** All roofs of an area get the same sky, from cells of about 50 km or more.
- **New buildings.** The heights are from 2023.
- **Accuracy of outlines.** Both building maps can miss the same building.

---

## Data licences

The files in `results/` contain data from OpenStreetMap (© OpenStreetMap contributors, ODbL 1.0) and Google Open
Buildings (CC BY 4.0 or ODbL 1.0), so the building outlines in them are shared under the ODbL 1.0. They also use modified Copernicus
Sentinel data, MODIS data from NASA LP DAAC and data from NASA POWER. The Global Solar Atlas values are © World Bank Group and Solargis, CC BY 4.0.

---

<div align="center">

<h3>Tanish Poddar</h3>

<a href="https://tanisheesh.in"><img src="https://img.shields.io/badge/Website-tanisheesh.in-111111?style=flat-square&logo=googlechrome&logoColor=white" alt="Website"></a>
<a href="https://linkedin.com/in/tanisheesh"><img src="https://img.shields.io/badge/LinkedIn-tanisheesh-0A66C2?style=flat-square" alt="LinkedIn"></a>
<a href="https://github.com/tanisheesh"><img src="https://img.shields.io/badge/GitHub-tanisheesh-181717?style=flat-square&logo=github&logoColor=white" alt="GitHub"></a>
<a href="mailto:hi@tanisheesh.in"><img src="https://img.shields.io/badge/Email-hi%40tanisheesh.in-EA4335?style=flat-square&logo=gmail&logoColor=white" alt="Email"></a>

</div>
