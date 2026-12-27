"""The whole analysis of one area, from its corners to a ranked list of roofs."""

import datetime
import time
from collections.abc import Callable
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass
from typing import Any, Protocol

import geopandas as gpd
import numpy as np
import pandas as pd
import shapely

from solarsight.buildings import inside, merge_footprints
from solarsight.errors import InvalidAreaError, NoBuildingsError, SolarSightError, SourceError
from solarsight.models import (
    Analysis,
    BBox,
    PanelAssumptions,
    SkySummary,
    SolarSummary,
    Totals,
)
from solarsight.raster import Grid, Raster
from solarsight.scoring import paper_scores
from solarsight.settings import Settings
from solarsight.shading import REACH_M, shading_losses
from solarsight.solar import SolarYear, solar_year
from solarsight.sources import earth_engine, nasa_power, osm
from solarsight.sources.earth_engine import HEIGHT_SCALE_M, SENTINEL_SCALE_M, Sky
from solarsight.sources.http import JsonClient
from solarsight.sources.nasa_power import Weather
from solarsight.sources.osm import Footprint

NEARBY_M = 10.0
# Lower values mean that the height data shows no building there, for example a newer one.
MIN_HEIGHT_M = 2.5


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

    def weather(self, latitude: float, longitude: float, year: int) -> Weather:
        return nasa_power.fetch_weather(self._client, latitude, longitude, year)


@dataclass
class _Answers:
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
        raise InvalidAreaError(
            f"The area has {bbox.area_km2:.2f} km2. At most {settings.max_area_km2:g} km2 "
            "can be analysed at once."
        )


def analyse(
    bbox: BBox,
    sources: Sources,
    settings: Settings,
    panels: PanelAssumptions | None = None,
    today: datetime.date | None = None,
) -> Analysis:
    check_area(bbox, settings)
    panels = panels or PanelAssumptions()
    today = today or datetime.datetime.now(datetime.UTC).date()
    year = nasa_power.last_full_year(today)
    latitude, longitude = bbox.center
    answers = _Answers([], {})
    started = time.perf_counter()

    # Buildings just outside can still throw a shadow into the area.
    wide = bbox.padded(REACH_M)
    epsg = bbox.utm_epsg
    height_grid = Grid.covering(metric_bounds(wide, epsg), epsg, HEIGHT_SCALE_M)
    sky_grid = Grid.covering(metric_bounds(bbox.padded(30), epsg), epsg, SENTINEL_SCALE_M)

    with ThreadPoolExecutor(max_workers=5) as pool:

        def start[T](name: str, action: Callable[[], T]) -> Future[T]:
            return pool.submit(answers.timed, name, action)

        weather = start("sunlight", lambda: sources.weather(latitude, longitude, year))
        mapped = start("map", lambda: sources.mapped(wide))
        detected = heights = sky = None
        if sources.has_satellite:
            detected = start("open_buildings", lambda: sources.detected(wide))
            heights = start("heights", lambda: sources.heights(wide, height_grid))
            sky = start("sentinel2", lambda: sources.sky(bbox, sky_grid, year))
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

    roofs["shading_loss"] = shading_losses(
        roofs.geometry.to_numpy(),
        roofs.height_m.to_numpy(dtype=float),
        everything.geometry.to_numpy(),
        everything.height_m.to_numpy(dtype=float),
        solar,
    )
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
        solar=_solar_summary(solar),
        sky=_sky_summary(sky_layers, year),
        totals=_totals(roofs),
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


def _solar_summary(solar: SolarYear) -> SolarSummary:
    return SolarSummary(
        weather_year=solar.year,
        climate_years=solar.climate_years,
        ghi_kwh_m2=round(solar.ghi_kwh_m2, 1),
        plane_kwh_m2=round(solar.plane_kwh_m2, 1),
        tilt_degrees=solar.tilt,
        azimuth_degrees=solar.azimuth,
        row_density=round(solar.row_density, 5),
        yield_kwh_per_kw=round(solar.annual_kwh, 1),
        monthly_yield_kwh_per_kw=[round(float(value), 1) for value in solar.monthly_kwh],
        low_year_factor=round(solar.low_year_factor, 3),
    )


def _sky_summary(sky: Sky | None, year: int) -> SkySummary | None:
    if sky is None:
        return None
    return SkySummary(
        year=year,
        scenes=sky.scenes,
        cloud_frequency=_median(sky.cloud_frequency),
        ndvi=_median(sky.ndvi),
    )


def _median(raster: Raster) -> float | None:
    known = raster.values[np.isfinite(raster.values)]
    return round(float(np.median(known)), 3) if known.size else None


def _totals(roofs: gpd.GeoDataFrame) -> Totals:
    unshaded = (roofs.annual_kwh / (1 - roofs.shading_loss)).sum()
    return Totals(
        buildings=len(roofs),
        roof_area_m2=round(float(roofs.roof_area_m2.sum()), 1),
        usable_area_m2=round(float(roofs.usable_area_m2.sum()), 1),
        panels=int(roofs.panels.sum()),
        capacity_kw=round(float(roofs.capacity_kw.sum()), 1),
        annual_kwh=round(float(roofs.annual_kwh.sum()), 0),
        shading_loss=round(float(1 - roofs.annual_kwh.sum() / unshaded), 4),
        without_height=int(roofs.height_m.isna().sum()),
    )


COLUMNS: dict[str, int] = {
    "roof_area_m2": 1,
    "usable_area_m2": 1,
    "capacity_kw": 2,
    "annual_kwh": 0,
    "yield_kwh_per_kw": 1,
    "shading_loss": 4,
    "height_m": 1,
    "cloud_frequency": 3,
    "ndvi_nearby": 2,
    "paper_score": 3,
}


def to_geojson(roofs: gpd.GeoDataFrame) -> dict[str, Any]:
    outlines = shapely.set_precision(roofs.geometry.to_crs(4326).to_numpy(), 1e-6)
    features = []
    for outline, row in zip(outlines, roofs.to_dict("records"), strict=True):
        properties: dict[str, Any] = {
            "rank": int(row["rank"]),
            "id": row["source_id"],
            "name": row["name"],
            "source": row["source"],
            "panels": int(row["panels"]),
        }
        for column, digits in COLUMNS.items():
            value = float(row[column])
            properties[column] = round(value, digits) if np.isfinite(value) else None
        if properties["height_m"] is None:
            # Its energy is counted without shade, and that is not the same as a loss of zero.
            properties["shading_loss"] = None
        geometry = shapely.geometry.mapping(outline)
        features.append({"type": "Feature", "properties": properties, "geometry": geometry})
    return {"type": "FeatureCollection", "features": features}
