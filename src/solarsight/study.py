"""The study of docs/PROTOCOL.md: `solarsight study` runs it again and writes results/."""

import datetime
import json
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from functools import partial
from pathlib import Path
from typing import Any

import geopandas as gpd
import numpy as np
import numpy.typing as npt
import shapely

from solarsight.buildings import Shapes, find_shift, inside, same_buildings, to_table
from solarsight.errors import SolarSightError
from solarsight.exports.files import write_all
from solarsight.exports.report import equality_plot
from solarsight.models import Analysis, BBox, MoneyAssumptions, PanelAssumptions
from solarsight.pipeline import LiveSources, analyse, metric_bounds
from solarsight.raster import Grid, Raster
from solarsight.scoring import paper_scores, rank_correlation
from solarsight.settings import Settings
from solarsight.solar import solar_year
from solarsight.sources import earth_engine, solar_atlas
from solarsight.sources.earth_engine import SENTINEL_SCALE_M, Sky
from solarsight.sources.http import JsonClient
from solarsight.sources.nasa_power import Weather
from solarsight.sources.osm import Footprint

Array = npt.NDArray[np.float64]

YEAR = 2025
STUDY_DAY = datetime.date(2026, 12, 27)
POINTS = {
    "Chennai": (12.82, 80.04),
    "Delhi": (28.61, 77.21),
    "Mumbai": (19.08, 72.88),
    "Bengaluru": (12.97, 77.59),
    "Kolkata": (22.57, 88.36),
    "Jaipur": (26.91, 75.79),
    "Guwahati": (26.14, 91.74),
    "Leh": (34.15, 77.58),
    "Nairobi": (-1.29, 36.82),
    "Madrid": (40.42, -3.70),
    "Berlin": (52.52, 13.40),
    "Phoenix": (33.45, -112.07),
}
CASE = "Kattankulathur"
AREAS = {
    CASE: BBox(west=80.04, south=12.82, east=80.05, north=12.826),
    "Bengaluru, Indiranagar": BBox(west=77.636, south=12.974, east=77.644, north=12.981),
    "Ahmedabad, Navrangpura": BBox(west=72.555, south=23.034, east=72.563, north=23.041),
    "Jaipur, C-Scheme": BBox(west=75.797, south=26.906, east=75.805, north=26.913),
}
AROUND_M = 30.0


class SavedSources:
    """Answers of one area, kept so that a changed assumption does not ask the network again."""

    has_satellite = True

    def __init__(self, live: LiveSources, height_factor: float = 1.0) -> None:
        self._live = live
        self._saved: dict[str, Any] = {}
        self.height_factor = height_factor

    def _once(self, name: str, *arguments: Any) -> Any:
        if name not in self._saved:
            self._saved[name] = getattr(self._live, name)(*arguments)
        return self._saved[name]

    def mapped(self, bbox: BBox) -> list[Footprint]:
        found: list[Footprint] = self._once("mapped", bbox)
        return [
            item if item.height_m is None else replace(item, height_m=item.height_m * factor)
            for factor in (self.height_factor,)
            for item in found
        ]

    def detected(self, bbox: BBox) -> list[Footprint]:
        return list(self._once("detected", bbox))

    def heights(self, bbox: BBox, grid: Grid) -> Raster:
        raster: Raster = self._once("heights", bbox, grid)
        return Raster(raster.grid, raster.values * self.height_factor)

    def sky(self, bbox: BBox, grid: Grid, year: int) -> Sky:
        sky: Sky = self._once("sky", bbox, grid, year)
        return sky

    def weather(self, latitude: float, longitude: float, year: int) -> Weather:
        weather: Weather = self._once("weather", latitude, longitude, year)
        return weather


def compare_yield(live: LiveSources, client: JsonClient, place: str) -> dict[str, Any]:
    """Q1: one kilowatt without shade, against the Global Solar Atlas."""
    latitude, longitude = POINTS[place]
    atlas = solar_atlas.fetch_yield(client, latitude, longitude)
    weather = live.weather(latitude, longitude, YEAR)
    # At the equator the atlas can answer -1 degrees: panels that lean the other way.
    tilt = max(atlas["OPTA"], 0)
    model = solar_year(weather, latitude, longitude, PanelAssumptions(tilt_degrees=tilt))
    return {
        "place": place,
        "tilt": tilt,
        "model_kwh_per_kw": round(model.annual_kwh, 1),
        "atlas_kwh_per_kw": round(atlas["PVOUT_csi"], 1),
        "difference_percent": round((model.annual_kwh / atlas["PVOUT_csi"] - 1) * 100, 1),
        "model_ghi": round(model.ghi_kwh_m2, 1),
        "atlas_ghi": round(atlas["GHI"], 1),
        "ghi_difference_percent": round((model.ghi_kwh_m2 / atlas["GHI"] - 1) * 100, 1),
    }


def compare_footprints(sources: SavedSources, bbox: BBox) -> dict[str, Any]:
    """Q2: buildings that both sources know, before and after the shift between them."""
    tables = [
        to_table(footprints, bbox.utm_epsg)
        for footprints in (sources.mapped(bbox), sources.detected(bbox))
    ]
    shift = find_shift(tables[0], tables[1])
    area = shapely.box(*metric_bounds(bbox, bbox.utm_epsg))
    mapped, detected = (table[inside(table, area)].geometry.to_numpy() for table in tables)
    moved = shapely.transform(mapped, lambda points: points + np.array(shift))
    return {
        "openstreetmap": len(mapped),
        "open_buildings": len(detected),
        "shift_m": list(shift),
        "as_published": _size_difference(mapped, detected),
        "after_the_shift": _size_difference(moved, detected),
    }


def _size_difference(mapped: Shapes, detected: Shapes) -> dict[str, Any]:
    left, right, _ = same_buildings(mapped, detected)
    difference = shapely.area(detected[right]) / shapely.area(mapped[left]) - 1
    return {
        "in_both": len(left),
        "median_absolute_difference_percent": _percent(np.abs(difference)),
        "median_difference_percent": _percent(difference),
    }


def _percent(values: Array) -> float | None:
    return round(float(np.median(values)) * 100, 1) if len(values) else None


def _column(analysis: Analysis, name: str) -> Array:
    rows = [feature["properties"][name] for feature in analysis.buildings["features"]]
    return np.array([np.nan if value is None else value for value in rows], dtype=float)


def compare_ranking(analysis: Analysis) -> dict[str, Any]:
    """Q3: how much sunlight and clouds differ between roofs, and what the score ranks.

    A roof without a height is counted without shade, as in the energy. The same numbers for the
    roofs with a height show how much that matters.
    """
    has_cloud = np.isfinite(_column(analysis, "cloud_frequency"))
    has_height = np.isfinite(_column(analysis, "shading_loss"))
    return {
        **_ranking(analysis, has_cloud),
        "with_height": _ranking(analysis, has_cloud & has_height),
    }


def _ranking(analysis: Analysis, chosen: npt.NDArray[np.bool_]) -> dict[str, Any]:
    cloud, energy, area, loss = (
        _column(analysis, name)[chosen]
        for name in ("cloud_frequency", "annual_kwh", "roof_area_m2", "shading_loss")
    )
    if not len(energy):
        return {"roofs": 0}
    sunlight = 1 - np.nan_to_num(loss)
    result: dict[str, Any] = {
        "roofs": len(energy),
        "sunlight_p5_p95": _range(sunlight / np.median(sunlight)),
        "cloud_p5_p95": _range(cloud),
        "area_vs_energy": _rounded(rank_correlation(area, energy)),
    }
    for weight in (0.5, 0.7, 0.9):
        score = paper_scores(sunlight, cloud, weight)
        result[f"score_{weight}_vs_energy"] = _rounded(rank_correlation(score, energy))
    return result


def compare_clouds(sources: SavedSources, analysis: Analysis) -> dict[str, Any]:
    """Q4: a cloud does not care about roofs, so a link to brightness is a detection error."""
    bbox = analysis.bbox
    grid = Grid.covering(metric_bounds(bbox.padded(30), bbox.utm_epsg), bbox.utm_epsg, 10)
    clouds = sources.sky(bbox, grid, YEAR).cloud_frequency
    brightness = earth_engine.fetch_brightness(bbox, clouds.grid, YEAR)
    roofs = gpd.GeoDataFrame.from_features(analysis.buildings["features"], crs=4326)
    # Smaller roofs than two pixels show mostly what is around them.
    shapes = roofs.to_crs(bbox.utm_epsg).geometry.to_numpy()
    shapes = shapes[shapely.area(shapes) >= 2 * SENTINEL_SCALE_M**2]
    around = shapely.difference(shapely.buffer(shapes, AROUND_M), shapely.union_all(shapes))
    on_roof, beside, light = (
        clouds.medians(shapes),
        clouds.medians(around),
        brightness.medians(shapes),
    )
    if not all(np.isfinite(values).all() for values in (on_roof, beside, light)):
        raise SolarSightError("Some roofs have no satellite value. The study needs all of them.")
    return {
        "roofs": len(shapes),
        "brightness_correlation": _rounded(rank_correlation(light, on_roof)),
        "cloudy_on_roofs": _rounded(float(np.median(on_roof))),
        "cloudy_around": _rounded(float(np.median(beside))),
        "median_difference": _rounded(float(np.median(on_roof - beside))),
    }


def _rounded(value: float) -> float | None:
    return round(value, 3) if np.isfinite(value) else None


def _range(values: Array) -> list[float]:
    return [round(float(value), 3) for value in np.percentile(values, [5, 95])]


def compare_assumptions(sources: SavedSources, settings: Settings) -> list[dict[str, Any]]:
    """Q5: the total of the case area when one assumption changes."""

    def total(panels: PanelAssumptions, height_factor: float = 1.0) -> float:
        sources.height_factor = height_factor
        return analyse(AREAS[CASE], sources, settings, panels, STUDY_DAY).totals.annual_kwh

    default = total(PanelAssumptions())
    cases = {
        "Usable part of the roof 0.5 / 0.8": [
            total(PanelAssumptions(usable_fraction=value)) for value in (0.5, 0.8)
        ],
        "System loss 0.16 / 0.08": [
            total(PanelAssumptions(system_loss=value)) for value in (0.16, 0.08)
        ],
        "Tilt 5 / 20 degrees": [total(PanelAssumptions(tilt_degrees=value)) for value in (5, 20)],
        "Heights 25 % lower / higher": [
            total(PanelAssumptions(), factor) for factor in (0.75, 1.25)
        ],
    }
    sources.height_factor = 1.0
    return [
        {"assumption": name, "change_percent": [round((v / default - 1) * 100, 1) for v in values]}
        for name, values in cases.items()
    ]


def study_area(
    sources: SavedSources, bbox: BBox, settings: Settings
) -> tuple[Analysis, dict[str, Any]]:
    analysis = analyse(bbox, sources, settings, today=STUDY_DAY)
    if analysis.warnings:
        raise SolarSightError(f"{analysis.warnings[0]} The study needs every source.")
    return analysis, {
        "totals": analysis.totals.model_dump(),
        "yield_kwh_per_kw": analysis.solar.yield_kwh_per_kw,
        "footprints": compare_footprints(sources, bbox),
        "ranking": compare_ranking(analysis),
        "clouds": compare_clouds(sources, analysis),
    }


def run_study(folder: Path, settings: Settings, client: JsonClient) -> None:
    live = LiveSources(settings, client)
    folder.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=4) as pool:
        yields = list(pool.map(lambda place: compare_yield(live, client, place), POINTS))

    saved = {name: SavedSources(live) for name in AREAS}
    run_area = partial(study_area, settings=settings)
    with ThreadPoolExecutor(max_workers=2) as pool:
        analyses = dict(zip(AREAS, pool.map(run_area, saved.values(), AREAS.values()), strict=True))
    areas = {name: summary for name, (_, summary) in analyses.items()}
    write_all(analyses[CASE][0], MoneyAssumptions(), folder / "kattankulathur", title=CASE)

    errors = np.array([row["difference_percent"] for row in yields])
    study = {
        "date": STUDY_DAY.isoformat(),
        "weather_year": YEAR,
        "yield": {
            "mean_error_percent": round(float(errors.mean()), 1),
            "mean_absolute_error_percent": round(float(np.abs(errors).mean()), 1),
            "largest_absolute_error_percent": round(float(np.abs(errors).max()), 1),
            "places": yields,
        },
        "areas": areas,
        "assumptions": compare_assumptions(saved[CASE], settings),
    }
    text = json.dumps(study, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    (folder / "study.json").write_text(text, encoding="utf-8", newline="\n")
    pairs = np.array([[row["atlas_kwh_per_kw"], row["model_kwh_per_kw"]] for row in yields])
    labels = ("Global Solar Atlas (kWh per kW and year)", "SolarSight (kWh per kW and year)")
    equality_plot(pairs, folder / "yield.png", labels)
