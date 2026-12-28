# Ranking the rooftops of a neighbourhood by solar energy with open data: five checks of the inputs

**Tanish Poddar, Palak Maurya** · Preprint. Every number comes from `results/` in the repository and can be regenerated with `solarsight study`.

**Abstract.** Open data now covers what a first look at rooftop solar needs: building outlines, building heights, sunlight
and satellite images. We join them in SolarSight, a tool that estimates the yearly energy of every roof in an area of up to
1 km² and ranks the roofs, and we check five of its steps with a protocol written before the study. The yearly yield of one
kilowatt differs from the Global Solar Atlas by 3.7% on average over 12 places (largest 9.7%). OpenStreetMap and Google Open
Buildings lie 4 to 7 m apart in four Indian neighbourhoods. After moving one onto the other, 1.3 to 9.8 times as many
buildings are recognised as the same. A suitability score made of sunlight and cloud frequency, which describes a place, has
a rank correlation of only −0.02 to 0.30 with the energy of single roofs (−0.01 to 0.39 for roofs with a known height),
because it does not contain their size. Cloud
frequency from Sentinel-2 is not raised by bright roofs. The share of a roof that can hold panels moves the total by −29% to
+14%, more than losses, tilt or building heights. All comparisons are between models and data sets. None uses measurements
from real solar systems, and trees and roof structures are missing, so the shade loss of 1.6% to 3.0% is a lower limit.

---

## 1. Introduction

A housing society, a campus or a city ward with a limited budget has to decide which roofs get solar panels first. For that
it needs a list of its roofs with the energy that each one can make. Studies that produce such lists often start from laser
scans, stereo images or commercial imagery (Section 2), which a small group cannot get. Open sources have become good enough
for a first list, but each comes with its own errors, and these are easy to miss once the sources are joined.

This paper describes such a chain built only from free sources, and tests the steps where an error would change the list. It
continues earlier work [1], which scored places by satellite-derived sunlight and cloud frequency. While extending that
method from places to single roofs, we ran into the questions below.

- **RQ1.** Does the energy model agree with an independent one?
- **RQ2.** Do two open building maps agree on where a roof is and how large it is?
- **RQ3.** Can sunlight and cloud frequency rank the roofs of one neighbourhood?
- **RQ4.** Does the cloud frequency of a roof measure clouds, or is it raised by bright roofs?
- **RQ5.** Which assumption moves the total most?

**Contributions.** The parts of the chain are known methods. New are their combination for single roofs from open data, and
the checks:

- a yearly yield within 10% of the Global Solar Atlas at all 12 places, with sunlight data as the main cause of the largest
  difference (Section 4.1);
- a measured shift of 4 to 7 m between OpenStreetMap and Open Buildings in four Indian neighbourhoods, and a simple search
  that finds it and lowers the risk of double counting (Section 4.2);
- evidence that a score of conditions does not rank neighbouring roofs by energy, for three choices of its weights
  (Section 4.3);
- a negative result: bright roofs are not counted as clouds more often in the four areas (Section 4.4);
- a ranking of the assumptions by their effect on the total (Section 4.5);
- the code, a public website and all saved results.

---

## 2. Related work

**Scale and detail.** Castellanos et al. [2] compare methods for rooftop solar in cities and describe the trade between the
number of cities a study covers and its spatial detail. At one end, Joshi et al. [3] assess the whole world with a machine
learning method and estimate 27 PWh per year from 0.2 million km² of rooftops. They report totals per region, not
single roofs. SolarSight works at the other end, on single roofs of one neighbourhood.

**Single roofs in India.** Singla and Kalase [4] combine 50 cm satellite images with a 1 m elevation model and ground
stations for areas in Ahmedabad, Gandhinagar and Delhi. Rastogi [5] uses 0.28 m Cartosat-3 images and Cartosat-1 stereo
heights for Ahmedabad and reports that shade lowers the yearly potential of all buildings by 29%. Our loss for a part of the
same city is 3.0%. The two numbers use different height data, areas and definitions, and we return to this gap in Section 5.
Both studies depend on imagery that is not open. A data set for Pune [6] joins OpenStreetMap outlines with NASA POWER and
Sentinel-2 values, as we do, for exploring a whole city.

**Building maps.** Herfort et al. [7] estimate that OpenStreetMap contains more than 80% of the buildings in 1,848 of 13,189
urban centres, and less than 20% in 9,163. Google Open Buildings [8] fills much of this gap with outlines detected in
satellite images, and a second data set adds yearly building heights from Sentinel-2 [9]. The website of Open Buildings says
that its outlines can appear offset where other images are used. Vargas-Muñoz et al. [10] align OpenStreetMap buildings with
images by a Markov random field that gives nearby buildings similar vectors. We need no image: one shift per small area is found
from the two maps alone.

**Energy.** We use the open library pvlib [11], the split of sunlight by Erbs et al. [12], and the loss model of PVWatts [13].

---

## 3. Method

### 3.1 Energy of one kilowatt

Hourly sunlight, temperature and wind of 2025 come from NASA POWER [14]. Every month is scaled to its mean sunlight from 2001
to 2025. The total is split into direct and diffuse light with the Erbs model, because the separate values of NASA POWER did
not add up to its total near Chennai. The Hay-Davies model moves the light to the tilted panel, the panel temperature follows
from the Sandia model for an open rack, and the output from PVWatts with a temperature coefficient of −0.35% per degree, 96%
inverter efficiency and 11.3% system losses. That is the 14% of PVWatts without its 3% for shade, which we compute ourselves.
The tilt is close to the latitude, between 10 and 20 degrees, and the panels face the equator.

### 3.2 Roofs

Outlines come from OpenStreetMap and from Open Buildings (version 3, confidence of at least 0.7), both projected to metres.
Let two outlines be the same building when they share at least half of their joint area. We move one map in steps of 2 m, then
1 m, up to 8 m (9 m with the last step) in each direction, and take the shift with the largest sum of shared parts. It is used only when it
is at least 20% better than no shift. All OpenStreetMap buildings stay, and an Open Buildings outline is added when at most
10% of it lies on them. Roofs below 15 m² are left out.

Of each roof, 70% counts as usable. Rows of panels are spaced so that they do not shade each other between 10 and 14 h in
midwinter. A panel has 350 W and 1.7 m². The energy of a roof is its capacity times the yield, less the shade.

### 3.3 Shade

Heights come from OpenStreetMap where it has them, and otherwise from the Open Buildings temporal data of 2023 [9]. For one point on a small roof and up to five on a
roof above 150 m², we compute the skyline in 72 directions from all taller buildings within 150 m. Direct light from below
the skyline is lost, and so is the part of the diffuse sky behind it. A building without a known height casts no shade.

### 3.4 Score of conditions

For comparison we compute the score of [1] for each roof: `S = 0.7 · I/Imax + 0.3 · (1 − F)`. Here `I` is the sunlight of the
roof after shade, and `F` the share of Sentinel-2 views of 2025 in which its pixels are cloudy, with a cloud probability of
at least 40%.

### 3.5 Protocol, places and computing

The questions, places, measures and decision rules were written down before the study ran, on the same day. While the model
was built, it had been tried on Kattankulathur and on one block in Berlin, and its yield near Chennai had been compared with the atlas.
That comparison led to the Erbs split above. Three things changed after the first run. The shift of Section 3.2 was added when few
buildings matched, and the ranking and cloud questions were run again with the corrected roofs. The tilt for Nairobi, −1 degree in
the atlas, was set to 0. The roofs with a known height were added as a second group for RQ3 after a review.

RQ1 uses 12 places, eight of them in India, at the tilt the atlas [15] calls best. RQ2 to RQ4 use four areas of 0.6 to 0.7 km²:
Kattankulathur near Chennai, Indiranagar in Bengaluru, Navrangpura in Ahmedabad and C-Scheme in Jaipur. RQ5 uses the first.
The rule for RQ1 was "agrees" below 10% on average and 20% at any place. The rule for RQ3 was that a rank correlation (Spearman) below 0.5 in most areas means the score does not rank roofs by energy.

The study is deterministic for given inputs. Two complete runs on the same day gave the same numbers. One takes about
a minute on a laptop with an AMD Ryzen 5 5625U and 16 GB of memory, most of it waiting for the data sources, with Python 3.12, pvlib 0.16.2, GeoPandas 1.2.1 and Shapely 2.2.0. We give all places and areas and no
confidence intervals, because they were chosen by hand and are not a random sample.

---

## 4. Results

### 4.1 RQ1: the yield agrees with the atlas

The mean difference is −0.7%, the mean absolute difference 3.7% and the largest 9.7%, so by the rule set before, the two
agree. Figure 1 shows all places. In Nairobi (+9.7%) nearly all of the difference is already in the sunlight (+9.3%). In
Berlin (−9.4%) and Madrid (−4.9%) it is not, since the sunlight differs by only −3.0% and −1.3%. There the cause is in the
model, possibly the diffuse light at low sun, which we did not test further.

![Yearly energy of one kilowatt from SolarSight against the Global Solar Atlas at 12 places. The line marks equal values.](yield.png)

**Table 1.** Yearly energy of one kilowatt without shade, and the difference in yearly sunlight on flat ground.

| Place | SolarSight (kWh) | Atlas (kWh) | Difference | Difference in sunlight |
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

### 4.2 RQ2: the two maps are shifted

The maps lie 4 to 7 m apart in all four areas. That is about the size of a small roof, so without a correction the same
building can be listed twice. After the shift, 21 instead of 16 buildings match in Kattankulathur, and 94 instead of 12 in
Jaipur. The outlines still differ in size. The median absolute difference in area is 7.5% to 20.0%, and in Bengaluru and
Ahmedabad it is larger after the shift, perhaps because the shift also brings in pairs that fit less well.

**Table 2.** Buildings in both maps, up to 150 m outside the areas, before and after the shift.

| Area | OpenStreetMap | Open Buildings | Shift | Matched before | Matched after | Median difference in area after |
|---|---|---|---|---|---|---|
| Kattankulathur | 47 | 512 | 5 m | 16 | 21 | 7.5% |
| Bengaluru | 1,518 | 1,823 | 4 m | 167 | 754 | 17.1% |
| Ahmedabad | 491 | 1,202 | 6 m | 37 | 364 | 13.3% |
| Jaipur | 191 | 1,082 | 7 m | 12 | 94 | 20.0% |

### 4.3 RQ3: conditions do not rank roofs

The score has a rank correlation of −0.02 to 0.30 with the yearly energy, and between −0.05 and 0.31 with the other two weights. By the rule set before, it does
not rank neighbouring roofs by how much they can produce. This does not speak against the score as a description of a place,
which is what it was made for. The reason is simple. Between the 5th and the 95th percentile of the roofs in Kattankulathur,
sunlight after shade runs from 0.77 to 1.00 of the median, while the roof area runs from 21 to 1,943 m². The score does not
contain the area.

Roofs without a known height enter these numbers without shade. For the roofs with a height alone, the correlation is 0.27
in Kattankulathur, −0.01 in Bengaluru, 0.39 in Ahmedabad and 0.39 in Jaipur, and at most 0.44 with the other weights. The
score comes closer to the energy there, but stays below the limit of 0.5. In Kattankulathur, sunlight then runs from 0.71
to 1.02 of the median.

The last column of Table 3 is close to 1 by construction, since the energy is computed from the area. It shows how little
shade changes the order in this model, and is no evidence about real roofs.

**Table 3.** Rank correlation with the yearly energy for three weights of sunlight in the score, and for the roof area alone.

| Area | Roofs | Score, 0.5 | Score, 0.7 | Score, 0.9 | Roof area |
|---|---|---|---|---|---|
| Kattankulathur | 438 | 0.14 | 0.10 | 0.01 | 0.995 |
| Bengaluru | 1,616 | −0.05 | −0.02 | 0.04 | 0.998 |
| Ahmedabad | 1,010 | 0.31 | 0.30 | 0.25 | 0.997 |
| Jaipur | 743 | 0.28 | 0.28 | 0.21 | 0.997 |

### 4.4 RQ4: bright roofs are not counted as clouds

Bright surfaces can look like clouds to a satellite, which would lower the score of white roofs. That was the concern behind RQ4, and
we did not find it. Brighter roofs have a lower cloud frequency in all four areas (rank correlation −0.15 to −0.70), and roofs are not
cloudier than the ground around them. We do not know the cause of the negative relation.

**Table 4.** Roofs large enough for the comparison, rank correlation of cloud frequency and brightness (Sentinel-2 band 2), and median
share of cloudy views.

| Area | Roofs | Correlation | On roofs | Around them |
|---|---|---|---|---|
| Kattankulathur | 147 | −0.15 | 66.3% | 66.3% |
| Bengaluru | 450 | −0.46 | 60.2% | 61.4% |
| Ahmedabad | 410 | −0.70 | 52.3% | 56.2% |
| Jaipur | 240 | −0.54 | 42.9% | 46.4% |

### 4.5 RQ5: the usable part of the roof matters most

No satellite source tells how much of a roof is free, and this number moves the total most. A flatter tilt raises the total,
although each panel makes a little less, because the rows can stand closer together.

**Table 5.** Change of the yearly energy of Kattankulathur when one assumption takes its low and its high value.

| Assumption | Values | Change |
|---|---|---|
| Usable part of the roof (0.7) | 0.5 / 0.8 | −28.7% / +14.3% |
| Tilt (13 degrees) | 5 / 20 | +7.9% / −5.6% |
| System loss (0.113) | 0.16 / 0.08 | −5.3% / +3.7% |
| Building heights | −25% / +25% | +1.0% / −0.9% |

### 4.6 The four areas

If every usable roof were covered, the areas would make 31 to 53 GWh per year. Figure 2 shows the roofs of one of them. In
Kattankulathur, the area of the earlier study [1], we find 438 roofs. The energy model and the building data are new, so the
totals of the two studies are not comparable.

![Yearly energy of the 438 roofs in Kattankulathur, on a logarithmic colour scale. Buildings: OpenStreetMap contributors (ODbL) and Google Open Buildings.](map.png)

**Table 6.** Result for each area. "Without height" counts the roofs whose height is not known.

| Area | Roofs | Roof area (m²) | Capacity (MW) | Energy (GWh per year) | Lost to shade | Without height |
|---|---|---|---|---|---|---|
| Kattankulathur | 438 | 183,101 | 22.7 | 34.5 | 2.5% | 151 |
| Bengaluru | 1,616 | 269,930 | 33.2 | 52.5 | 2.0% | 106 |
| Ahmedabad | 1,010 | 202,940 | 21.6 | 34.9 | 3.0% | 101 |
| Jaipur | 743 | 183,226 | 18.7 | 30.7 | 1.6% | 163 |

---

## 5. Threats to validity

- **No measurements.** The atlas is a second model with its own uncertainty, given as 6.0% to 41.6% for the simulated energy
  [15]. Agreement of two models can hide an error that both share. Metered solar systems are the test that is missing.
- **Shade is a lower limit.** Trees, water tanks, stairs and roof edges are not in the data, and 7% to 34% of the roofs have
  no height. The 29% that Rastogi [5] reports for Ahmedabad shows how large the gap can be with other data and definitions.
- **Coarse sunlight.** The sunlight comes in cells of about 1 degree, so all roofs of an area share one record. Hills,
  coasts and haze inside a cell are not seen. A mean over 25 years also says little about the next year.
- **Panel model.** Losses by reflection at flat angles are not modelled on their own, and the atlas does include them.
- **Few places.** Eight of the 12 points and all four areas are in India, and the areas were chosen by hand. The results on
  the shift should not be carried over to other regions without a check.
- **No truth for outlines.** Agreement of two maps does not show that either is right, and both can miss the same building.
- **One shift per area.** Tiles of different images inside an area can differ from each other.
- **Protocol.** It was written together with the model, on the day of the study, and was not registered with a third party.

---

## 6. Conclusion

Open data is enough for a first list of roofs in a neighbourhood. The energy of one kilowatt agrees with an established atlas
within 10% at all 12 places (RQ1). Two open building maps must be aligned before they are joined, by 4 to 7 m in our areas
(RQ2). A score of sunlight and clouds describes a place, and ranking single roofs needs their size as well (RQ3). Bright
roofs did not raise the cloud frequency (RQ4). The usable part of the roof is the assumption most worth checking on site
(RQ5). The next step is a comparison with metered systems and with better data on shade.

---

## Broader impact

A list like this can steer money, so a wrong entry can cost an owner. The website calls every number an estimate, lets users
change the assumptions, and says that a visit to the roof is needed. The outlines show buildings that are already public in
both maps, and no personal data is used. Small roofs rank low by design, so the list should not be the only basis for support
programmes, which would otherwise pass over small homes.

---

## Use of AI

The authors proposed the topic, set the scope and requirements, and are responsible for the content. An AI coding assistant
(Claude Code) wrote the code of this version, searched the literature, ran the study and drafted the text under the authors'
direction.

---

## Code and data

Code: [github.com/tanisheesh/SolarSight](https://github.com/tanisheesh/SolarSight), GPL-3.0. Website:
[solarsight.tanisheesh.in](https://solarsight.tanisheesh.in). The saved results in `results/` contain outlines from
OpenStreetMap contributors and are shared under the ODbL 1.0. Open Buildings is available under CC BY 4.0 or ODbL 1.0, the
Global Solar Atlas values are © World Bank Group and Solargis under CC BY 4.0, and the satellite values are modified
Copernicus Sentinel data. `uv sync` and `uv run solarsight study` repeat the study. They need a free Google Earth Engine
project. The building maps change over time, so counts can differ a little later.

---

## References

1. P. Maurya, T. Poddar and Vijayakumaran C. SolarSight: Solar Energy Potential Mapping using Satellite Imagery and
   Geospatial Analysis. International Scientific Journal of Engineering and Management 5(10), 2026. [doi:10.55041/ISJEM08720](https://doi.org/10.55041/ISJEM08720).
2. S. Castellanos, D. A. Sunter and D. M. Kammen. Rooftop solar photovoltaic potential in cities: how scalable are assessment
   approaches? Environmental Research Letters 12, 125005, 2017.
   [doi:10.1088/1748-9326/aa7857](https://doi.org/10.1088/1748-9326/aa7857). *Abstract read.*
3. S. Joshi, S. Mittal, P. Holloway, P. R. Shukla, B. Ó Gallachóir and J. Glynn. High resolution global spatiotemporal
   assessment of rooftop solar photovoltaics potential for renewable electricity generation. Nature Communications 12, 5738,
   2021. [doi:10.1038/s41467-021-25720-2](https://doi.org/10.1038/s41467-021-25720-2). *Abstract read.*
4. J. G. Singla and A. Kalase. Solar potential analysis over Indian cities using high-resolution satellite imagery and DEM.
   [arXiv 2411.04610](https://arxiv.org/abs/2411.04610), 2024. *Abstract and results read.*
5. K. Rastogi. Integrated approach of Deep Learning & 3D GIS for characterizing Building Rooftop Solar Energy Potential in
   Cities. [Slides](https://ggim.un.org/2unwgic/documents/Kriti%20Rastogi.pdf), Second United Nations World Geospatial
   Information Congress, 2022.
6. S. Khare. City-Scale Rooftop Solar Potential Dataset for Pune, India Using OpenStreetMap, NASA POWER, Sentinel-2, and SRTM.
   [IEEE DataPort](https://ieee-dataport.org/documents/city-scale-rooftop-solar-potential-dataset-pune-india-using-openstreetmap-nasa-power).
   *Description read.*
7. B. Herfort, S. Lautenbach, J. Porto de Albuquerque, J. Anderson and A. Zipf. A spatio-temporal analysis investigating
   completeness and inequalities of global urban building data in OpenStreetMap. Nature Communications 14, 3985, 2023.
   [doi:10.1038/s41467-023-39698-6](https://doi.org/10.1038/s41467-023-39698-6). *Abstract read.*
8. W. Sirko et al. Continental-Scale Building Detection from High Resolution Satellite Imagery.
   [arXiv 2107.12283](https://arxiv.org/abs/2107.12283), 2021. *Abstract read.*
9. W. Sirko et al. High-Resolution Building and Road Detection from Sentinel-2.
   [arXiv 2310.11622](https://arxiv.org/abs/2310.11622), 2023. *Abstract and height section read.*
10. J. E. Vargas-Muñoz, S. Lobry, A. X. Falcão and D. Tuia. Correcting rural building annotations in OpenStreetMap using
    convolutional neural networks. ISPRS Journal of Photogrammetry and Remote Sensing, 2019.
    [doi:10.1016/j.isprsjprs.2018.11.010](https://doi.org/10.1016/j.isprsjprs.2018.11.010). *Abstract read.*
11. K. S. Anderson, C. W. Hansen, W. F. Holmgren, A. R. Jensen, M. A. Mikofski and A. Driesse. pvlib python: 2023 project
    update. Journal of Open Source Software 8(92), 5994, 2023.
    [doi:10.21105/joss.05994](https://doi.org/10.21105/joss.05994). *Summary read.*
12. D. G. Erbs, S. A. Klein and J. A. Duffie. Estimation of the diffuse radiation fraction for hourly, daily and
    monthly-average global radiation. Solar Energy 28(4), 293–302, 1982.
    [doi:10.1016/0038-092X(82)90302-4](https://doi.org/10.1016/0038-092X%2882%2990302-4). *Used through pvlib, summary read.*
13. A. P. Dobos. PVWatts Version 5 Manual. NREL/TP-6A20-62641, 2014.
    [OSTI 1158421](https://www.osti.gov/biblio/1158421). *Used through pvlib, summary read.*
14. NASA Langley Research Center. POWER Data Methodology.
    [power.larc.nasa.gov](https://power.larc.nasa.gov/docs/methodology/). Accessed in December 2026.
15. Solargis for the World Bank Group. Global Solar Atlas 2.0: Technical Report, 2019.
    [World Bank](https://documents1.worldbank.org/curated/en/529431592893043403/text/Global-Solar-Atlas-2-0-Technical-Report.txt).
    *Chapter 3 read in parts.*
