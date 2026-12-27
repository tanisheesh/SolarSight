# Study protocol

Written on 2026-12-27, before the study was run. It fixes the questions, places, measures and decision rules, so that the result cannot choose them.

**Seen before writing this:** while the model was built, it was tried on the Kattankulathur area (roof count, yearly energy) and on one block in Berlin, and its yield near Chennai was compared with the Global Solar Atlas. That comparison led to one change: the direct and diffuse sunlight of NASA POWER did not add up to its total there, so the split now comes from the Erbs model. None of the other places below had been looked at.

---

## Questions

| # | Question | Measure |
|---|---|---|
| Q1 | Does the energy model agree with an independent one? | Yearly kWh per kW against the Global Solar Atlas at 12 places: mean error and mean absolute error in percent |
| Q2 | Do two independent footprint sources agree on the size of a roof? | Median absolute difference in area of buildings found in both, and the share found in both |
| Q3 | Can sunlight and clouds rank the roofs of one neighbourhood? | Spread of sunlight and cloud frequency between roofs, and the rank correlation of the published score with yearly energy |
| Q4 | Does cloud frequency per roof measure clouds, or bright roofs? | Rank correlation of a roof's cloud frequency with its brightness (Sentinel-2 band 2), and the median cloud frequency on roofs minus that around them |
| Q5 | Which assumption moves the total most? | Change of the total when one assumption takes its low and its high value |

## Places

**Q1 (points):** Chennai 12.82, 80.04 · Delhi 28.61, 77.21 · Mumbai 19.08, 72.88 · Bengaluru 12.97, 77.59 · Kolkata 22.57, 88.36 · Jaipur 26.91, 75.79 · Guwahati 26.14, 91.74 · Leh 34.15, 77.58 · Nairobi -1.29, 36.82 · Madrid 40.42, -3.70 · Berlin 52.52, 13.40 · Phoenix 33.45, -112.07.

**Q2 to Q4 (areas: west, south, east, north):**

- Kattankulathur 80.04, 12.82, 80.05, 12.826 (the area of the ISJEM paper)
- Bengaluru, Indiranagar 77.636, 12.974, 77.644, 12.981
- Ahmedabad, Navrangpura 72.555, 23.034, 72.563, 23.041
- Jaipur, C-Scheme 75.797, 26.906, 75.805, 26.913

**Q5:** Kattankulathur.

## Fixed settings

- Sunlight: hours of 2025 from NASA POWER, each month scaled to its mean of 2001 to 2025.
- Q1 uses the tilt that the Global Solar Atlas calls best for each place, and default losses. No setting is tuned per place.
- Q2: two outlines are the same building when they share at least half of their joint area.
- Q3: weights 0.7 and 0.3, as published. A second run uses 0.5 and 0.9 for sunlight.
- Q5: usable part 0.5 and 0.8 (default 0.7), system loss 0.08 and 0.16 (0.113), tilt 5 and 20 degrees (13), heights 25 % lower and higher.

## Decision rules

- Q1: "agrees" means a mean absolute error below 10 % and no place above 20 %.
- Q3: if the published score has a rank correlation below 0.5 with yearly energy in most areas, it does not rank roofs by how much they can produce.
- Q4: "bright roofs are counted as clouds" needs a positive correlation in all four areas and a higher median on roofs than around them.

## Changes after the first run

- **2026-12-27, Q2:** the first run found very few buildings in both sources (Bengaluru 167 of 1,518). A check showed why: the two maps lie 4 to 7 m apart, because they were drawn on different aerial images. The pipeline now measures this shift and moves one map onto the other, so that a building is not counted twice. Q2 reports both numbers, before and after the shift. The other questions were run again with the corrected roofs, and their rules did not change.
- **2026-12-27, Q3:** a review pointed out that roofs without a height enter Q3 without shade. The study now also gives the same numbers for the roofs with a height alone. The rule and the first numbers did not change.
- **2026-12-27, Q1:** for Nairobi the atlas gives a best tilt of -1 degree. The model takes 0 there.

## What this study cannot show

There are no measurements from real solar systems or site visits here. The Global Solar Atlas is a second model, not the truth, and both footprint sources can miss the same building.

---
<div align="center">

<h3>Tanish Poddar</h3>

<a href="https://tanisheesh.in"><img src="https://img.shields.io/badge/Website-tanisheesh.in-111111?style=flat-square&logo=googlechrome&logoColor=white" alt="Website"></a>
<a href="https://linkedin.com/in/tanisheesh"><img src="https://img.shields.io/badge/LinkedIn-tanisheesh-0A66C2?style=flat-square" alt="LinkedIn"></a>
<a href="https://github.com/tanisheesh"><img src="https://img.shields.io/badge/GitHub-tanisheesh-181717?style=flat-square&logo=github&logoColor=white" alt="GitHub"></a>
<a href="mailto:hi@tanisheesh.in"><img src="https://img.shields.io/badge/Email-hi%40tanisheesh.in-EA4335?style=flat-square&logo=gmail&logoColor=white" alt="Email"></a>

</div>
