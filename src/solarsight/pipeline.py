"""The whole analysis of one area, from its corners to a ranked list of roofs."""

import datetime
import time
from collections.abc import Callable
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass
from typing import Protocol

import geopandas as gpd
import numpy as np
import pandas as pd
import shapely

from solarsight.answer import (
    shade_columns,
    sky_summary,
    solar_summary,
    to_geojson,
    totals_of,
)
from solarsight.buildings import inside, merge_footprints
from solarsight.errors import InvalidInputError, NoBuildingsError, SolarSightError, SourceError
from solarsight.models import (
    Analysis,
    BBox,
    LandCover,
    PanelAssumptions,
    Seasons,
)
from solarsight.raster import Grid, Raster
from solarsight.scoring import paper_scores
from solarsight.settings import Settings
from solarsight.shading import REACH_M, shade_roofs
from solarsight.solar import SolarYear, solar_year
from solarsight.sources import earth_engine, nasa_power, osm
from solarsight.sources.earth_engine import HEIGHT_SCALE_M, SENTINEL_SCALE_M, Sky
from solarsight.sources.http import JsonClient
from solarsight.sources.nasa_power import Weather
from solarsight.sources.osm import Footprint

NEARBY_M = 10.0
# Lower values mean that the height data shows no building there, for example a newer one.
MIN_HEIGHT_M = 2.5
FIRST_YEAR = 2019  # the first one with Sentinel-2 surface images of the whole world


class Sources(Protocol):
    """Everything that comes from the network. Tests replace it."""

    has_satellite: bool

    def mapped(self, bbox: BBox) -> list[Footprint]:
        """Buildings that people have drawn in OpenStreetMap."""

    def detected(self, bbox: BBox) -> list[Footprint]:
        """Buildings that Google found in satellite images."""

    def heights(self, bbox: BBox, grid: Grid) -> Raster:
        """Building height in metres for each cell of the grid."""

    def sky(self, bbox: BBox, grid: Grid, year: int) -> Sky:
        """Clouds and greenness over one year."""

    def seasons(self, bbox: BBox, year: int) -> Seasons:
        """Clouds and surface temperature for each month."""

    def land_cover(self, bbox: BBox) -> list[LandCover]:
        """What covers the ground, and how much of it is not steep."""

    def weather(self, latitude: float, longitude: float, year: int) -> Weather:
        """Sunlight, temperature and wind for each hour of one year."""


class LiveSources:
    def __init__(self, settings: Settings, client: JsonClient) -> None:
        self.has_satellite = settings.has_earth_engine
        self._settings = settings
        self._client = client

    def mapped(self, bbox: BBox) -> list[Footprint]:
        return osm.fetch_footprints(self._client, bbox)

    def detected(self, bbox: BBox) -> list[Footprint]:
        earth_engine.connect(self._settings)
        return earth_engine.fetch_open_buildings(bbox)

    def heights(self, bbox: BBox, grid: Grid) -> Raster:
        earth_engine.connect(self._settings)
        return earth_engine.fetch_heights(bbox, grid)

    def sky(self, bbox: BBox, grid: Grid, year: int) -> Sky:
        earth_engine.connect(self._settings)
        return earth_engine.fetch_sky(bbox, grid, year)

    def seasons(self, bbox: BBox, year: int) -> Seasons:
        earth_engine.connect(self._settings)
        return earth_engine.fetch_seasons(bbox, year)

    def land_cover(self, bbox: BBox) -> list[LandCover]:
        earth_engine.connect(self._settings)
        return earth_engine.fetch_land_cover(bbox)

    def weather(self, latitude: float, longitude: float, year: int) -> Weather:
        return nasa_power.fetch_weather(self._client, latitude, longitude, year)


@dataclass
class Answers:
    """Results of the parallel requests, with the time of each and what failed."""

    warnings: list[str]
    seconds: dict[str, float]

    def optional[T, D](self, future: Future[T] | None, fallback: D, effect: str) -> T | D:
        if future is None:
            return fallback
        try:
            return future.result()
        except SolarSightError as error:
            self.warnings.append(f"{error}. {effect}")
            return fallback

    def timed[T](self, name: str, action: Callable[[], T]) -> T:
        start = time.perf_counter()
        try:
            return action()
        finally:
            self.seconds[name] = round(time.perf_counter() - start, 2)


def check_area(bbox: BBox, settings: Settings) -> None:
    if bbox.area_km2 > settings.max_area_km2:
        raise InvalidInputError(
            f"The area has {bbox.area_km2:.2f} km2. At most {settings.max_area_km2:g} km2 "
            "can be analysed at once."
        )


def check_year(year: int | None, today: datetime.date) -> int:
    newest = nasa_power.last_full_year(today)
    if year is None:
        return newest
    if not FIRST_YEAR <= year <= newest:
        raise InvalidInputError(f"The year must be between {FIRST_YEAR} and {newest}.")
    return year


def analyse(
    bbox: BBox,
    sources: Sources,
    settings: Settings,
    panels: PanelAssumptions | None = None,
    today: datetime.date | None = None,
    year: int | None = None,
) -> Analysis:
    check_area(bbox, settings)
    panels = panels or PanelAssumptions()
    today = today or datetime.datetime.now(datetime.UTC).date()
    year = check_year(year, today)
    latitude, longitude = bbox.center
    answers = Answers([], {})
    started = time.perf_counter()

    # Buildings just outside can still throw a shadow into the area.
    wide = bbox.padded(REACH_M)
    epsg = bbox.utm_epsg
    height_grid = Grid.covering(metric_bounds(wide, epsg), epsg, HEIGHT_SCALE_M)
    sky_grid = Grid.covering(metric_bounds(bbox.padded(30), epsg), epsg, SENTINEL_SCALE_M)

    with ThreadPoolExecutor(max_workers=6) as pool:

        def start[T](name: str, action: Callable[[], T]) -> Future[T]:
            return pool.submit(answers.timed, name, action)

        weather = start("sunlight", lambda: sources.weather(latitude, longitude, year))
        mapped = start("map", lambda: sources.mapped(wide))
        detected = heights = sky = seasons = None
        if sources.has_satellite:
            detected = start("open_buildings", lambda: sources.detected(wide))
            heights = start("heights", lambda: sources.heights(wide, height_grid))
            sky = start("sentinel2", lambda: sources.sky(bbox, sky_grid, year))
            seasons = start("seasons", lambda: sources.seasons(bbox, year))
        else:
            answers.warnings.append(
                "Google Earth Engine is not set up. Heights, shading and cloud data are missing."
            )

    on_map: list[Footprint] = answers.optional(mapped, [], "Its buildings are missing.")
    seen: list[Footprint] = answers.optional(detected, [], "Only OpenStreetMap roofs are used.")
    everything = merge_footprints(on_map, seen, epsg)
    if everything.empty and isinstance(mapped.exception(), SolarSightError):
        # An empty answer would wrongly say that there are no buildings here.
        raise SourceError("Building maps", "no answer. Please try again in a few minutes")
    height_raster = answers.optional(heights, None, "Shading uses only heights from the map.")
    sky_layers = answers.optional(sky, None, "Cloud and vegetation data are missing.")
    months = answers.optional(seasons, None, "The months have no cloud and heat data.")
    solar = solar_year(weather.result(), latitude, longitude, panels)

    computing = time.perf_counter()
    if height_raster is not None and len(everything):
        measured = height_raster.medians(everything.geometry.to_numpy())
        measured[measured < MIN_HEIGHT_M] = np.nan
        everything["height_m"] = everything.height_m.fillna(pd.Series(measured))
    roofs = _roofs_in(everything, bbox)
    if roofs.empty:
        raise NoBuildingsError("No building was found in this area. Try a place with more roofs.")
    found = len(roofs)
    roofs = roofs.nlargest(settings.max_buildings, "roof_area_m2").reset_index(drop=True)
    if found > len(roofs):
        answers.warnings.append(f"Only the {len(roofs)} largest of {found} roofs are shown.")

    shade = shade_roofs(
        roofs.geometry.to_numpy(),
        roofs.height_m.to_numpy(dtype=float),
        everything.geometry.to_numpy(),
        everything.height_m.to_numpy(dtype=float),
        solar,
    )
    roofs["shading_loss"] = shade.loss
    for name, values in shade_columns(shade, everything).items():
        roofs[name] = values
    _add_energy(roofs, solar, panels)
    _add_sky(roofs, sky_layers)
    roofs["paper_score"] = paper_scores(
        solar.plane_kwh_m2 * (1 - roofs.shading_loss.to_numpy()), roofs.cloud_frequency.to_numpy()
    )
    roofs = roofs[roofs.panels > 0]
    if roofs.empty:
        raise NoBuildingsError("No roof in this area is large enough for a panel.")
    roofs = roofs.sort_values("annual_kwh", ascending=False, kind="stable").reset_index(drop=True)
    roofs["rank"] = roofs.index + 1

    answers.seconds["computing"] = round(time.perf_counter() - computing, 2)
    answers.seconds["total"] = round(time.perf_counter() - started, 2)
    return Analysis(
        bbox=bbox,
        area_km2=round(bbox.area_km2, 3),
        generated_on=today.isoformat(),
        panels=panels,
        solar=solar_summary(solar),
        climate=solar.climate,
        sky=sky_summary(sky_layers, year),
        seasons=months,
        totals=totals_of(roofs),
        footprint_sources={str(k): int(v) for k, v in roofs.source.value_counts().items()},
        buildings_left_out=found - len(roofs),
        warnings=answers.warnings,
        seconds=answers.seconds,
        buildings=to_geojson(roofs),
    )


def metric_bounds(bbox: BBox, epsg: int) -> tuple[float, float, float, float]:
    outline = gpd.GeoSeries([shapely.box(*bbox.as_tuple())], crs=4326).to_crs(epsg)
    west, south, east, north = outline.total_bounds
    return float(west), float(south), float(east), float(north)


def _roofs_in(table: gpd.GeoDataFrame, bbox: BBox) -> gpd.GeoDataFrame:
    if table.empty:
        return table
    area = gpd.GeoSeries([shapely.box(*bbox.as_tuple())], crs=4326).to_crs(table.crs).iloc[0]
    return table[inside(table, area)]


def _add_energy(roofs: gpd.GeoDataFrame, solar: SolarYear, panels: PanelAssumptions) -> None:
    roofs["usable_area_m2"] = roofs.roof_area_m2 * panels.usable_fraction
    covered = roofs.usable_area_m2 * solar.row_density
    roofs["panels"] = np.floor(covered / panels.module_area_m2).astype(int)
    roofs["capacity_kw"] = roofs.panels * panels.module_watts / 1000
    roofs["yield_kwh_per_kw"] = solar.annual_kwh * (1 - roofs.shading_loss)
    roofs["annual_kwh"] = roofs.capacity_kw * roofs.yield_kwh_per_kw


def _add_sky(roofs: gpd.GeoDataFrame, sky: Sky | None) -> None:
    roofs["cloud_frequency"] = np.nan
    roofs["ndvi_nearby"] = np.nan
    if sky is None:
        return
    shapes = roofs.geometry.to_numpy()
    roofs["cloud_frequency"] = sky.cloud_frequency.medians(shapes)
    around = shapely.difference(shapely.buffer(shapes, NEARBY_M), shapes)
    roofs["ndvi_nearby"] = sky.ndvi.medians(around)
