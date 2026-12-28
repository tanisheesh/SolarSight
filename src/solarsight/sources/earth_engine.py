"""Google Earth Engine: Open Buildings footprints and heights, and Sentinel-2 clouds."""

import datetime
import json
import threading
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from typing import Any

import ee
import numpy as np
from shapely.geometry import shape

from solarsight.errors import SourceError
from solarsight.models import BBox, LandCover, Seasons
from solarsight.raster import Grid, Raster
from solarsight.settings import Settings
from solarsight.sources.osm import Footprint, clean

SOURCE = "Google Earth Engine"
OPEN_BUILDINGS = "Google Open Buildings"
FOOTPRINTS = "GOOGLE/Research/open-buildings/v3/polygons"
HEIGHTS = "GOOGLE/Research/open-buildings-temporal/v1"
SENTINEL2 = "COPERNICUS/S2_SR_HARMONIZED"
CLOUD_PROBABILITY = "COPERNICUS/S2_CLOUD_PROBABILITY"
SURFACE_TEMPERATURE = "MODIS/061/MOD11A2"
LAND_COVER = "ESA/WorldCover/v200"  # the ground in 2021
TERRAIN = "COPERNICUS/DEM/GLO30_2024_1"

HEIGHT_YEAR = 2023  # the last year of the height data
HEIGHT_SCALE_M = 4
SENTINEL_SCALE_M = 10
MIN_CONFIDENCE = 0.7
MAX_FEATURES = 5000  # the most that one Earth Engine answer can hold
CLOUDY_PERCENT = 40  # the threshold of the published method
CLEAR_SCENE_PERCENT = 30
MILLISECONDS_PER_DAY = 86_400_000
KELVIN = 273.15
MODIS_STEP = 0.02
AROUND_MODIS_M = 1000  # one pixel, so that a small area always meets one
GENTLE_DEGREES = 5
COVER_NAMES = {
    10: "Trees",
    20: "Shrubs",
    30: "Grass",
    40: "Crops",
    50: "Buildings and roads",
    60: "Bare ground",
    70: "Snow and ice",
    80: "Water",
    90: "Wetland",
    95: "Mangroves",
    100: "Moss and lichen",
}

_lock = threading.Lock()
_connected: set[str] = set()


@dataclass(frozen=True)
class Sky:
    """What Sentinel-2 saw in one year."""

    scenes: int
    cloud_frequency: Raster
    ndvi: Raster


def connect(settings: Settings) -> None:
    """Sign in once per process."""
    with _lock:
        if settings.gee_project_id in _connected:
            return
        key = settings.service_account()
        credentials = ee.ServiceAccountCredentials(key["client_email"], key_data=json.dumps(key))
        _call(lambda: ee.Initialize(credentials, project=settings.gee_project_id))
        _connected.add(settings.gee_project_id)


def _call[T](action: Callable[[], T]) -> T:
    try:
        return action()
    except ee.EEException as error:
        # The original text can name the project, so only the kind of failure is passed on.
        raise SourceError(SOURCE, "the request failed") from error
    except OSError as error:
        raise SourceError(SOURCE, "no answer") from error


def _rectangle(bbox: BBox) -> Any:
    return ee.Geometry.Rectangle(list(bbox.as_tuple()), proj="EPSG:4326", geodesic=False)


def _pixels(image: Any, grid: Grid) -> dict[str, Raster]:
    request = {
        "expression": image.toFloat(),
        "fileFormat": "NUMPY_NDARRAY",
        "grid": {
            "dimensions": {"width": grid.columns, "height": grid.rows},
            "affineTransform": {
                "scaleX": grid.scale,
                "shearX": 0,
                "translateX": grid.left,
                "shearY": 0,
                "scaleY": -grid.scale,
                "translateY": grid.top,
            },
            "crsCode": f"EPSG:{grid.epsg}",
        },
    }
    answer = _call(lambda: ee.data.computePixels(request))
    return {
        name: Raster(grid, np.where(answer[name] < -9000, np.nan, answer[name]).astype(float))
        for name in answer.dtype.names
    }


def fetch_open_buildings(bbox: BBox) -> list[Footprint]:
    collection = (
        ee.FeatureCollection(FOOTPRINTS)
        .filterBounds(_rectangle(bbox))
        .filter(ee.Filter.gte("confidence", MIN_CONFIDENCE))
        .select(["full_plus_code"])
        .limit(MAX_FEATURES)
    )
    answer = _call(collection.getInfo)
    footprints = []
    for feature in answer["features"]:
        outline = clean(shape(feature["geometry"]))
        if outline is not None:
            code = feature["properties"].get("full_plus_code") or feature["id"]
            footprints.append(Footprint(code, OPEN_BUILDINGS, outline))
    return footprints


def fetch_heights(bbox: BBox, grid: Grid) -> Raster:
    """Building height in metres. The data covers Africa, South Asia and Latin America."""
    image = (
        ee.ImageCollection(HEIGHTS)
        .filterBounds(_rectangle(bbox))
        .filterDate(f"{HEIGHT_YEAR}-01-01", f"{HEIGHT_YEAR + 1}-01-01")
    )
    if not _call(image.size().getInfo):
        raise SourceError(OPEN_BUILDINGS, "there is no height data for this place")
    return _pixels(image.mosaic().select("building_height").unmask(-9999), grid)["building_height"]


def fetch_brightness(bbox: BBox, grid: Grid, year: int) -> Raster:
    """Median blue light (band 2) that the surface reflects in the clearest scenes."""
    scenes = (
        ee.ImageCollection(SENTINEL2)
        .filterBounds(_rectangle(bbox))
        .filterDate(f"{year}-01-01", f"{year + 1}-01-01")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", CLEAR_SCENE_PERCENT))
    )
    return _pixels(scenes.select("B2").median().unmask(-9999), grid)["B2"]


def fetch_sky(bbox: BBox, grid: Grid, year: int) -> Sky:
    """Share of cloudy views per pixel (s2cloudless), and the NDVI of the clearest scenes."""
    area, start, end = _rectangle(bbox), f"{year}-01-01", f"{year + 1}-01-01"
    clouds = ee.ImageCollection(CLOUD_PROBABILITY).filterBounds(area).filterDate(start, end)
    clear = (
        ee.ImageCollection(SENTINEL2)
        .filterBounds(area)
        .filterDate(start, end)
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", CLEAR_SCENE_PERCENT))
    )
    cloudy = clouds.map(lambda image: image.gte(CLOUDY_PERCENT).rename("cloudy")).mean()
    green = clear.map(lambda image: image.normalizedDifference(["B8", "B4"]).rename("ndvi"))

    with ThreadPoolExecutor(max_workers=3) as pool:
        times = pool.submit(_call, clouds.aggregate_array("system:time_start").getInfo)
        cloud_layer = pool.submit(_pixels, cloudy.unmask(-9999), grid)
        green_layer = pool.submit(_pixels, green.median().unmask(-9999), grid)
        # Neighbouring tiles repeat the same view, so days are counted.
        days = {int(moment) // MILLISECONDS_PER_DAY for moment in times.result()}
        if not days:
            raise SourceError(SOURCE, f"no Sentinel-2 images for {year}")
        return Sky(len(days), cloud_layer.result()["cloudy"], green_layer.result()["ndvi"])


def fetch_seasons(bbox: BBox, year: int) -> Seasons:
    """Clouds (Sentinel-2) and the surface temperature by day (MODIS) for each month."""
    area, start, end = _rectangle(bbox), f"{year}-01-01", f"{year + 1}-01-01"
    scale = 60 if bbox.area_km2 <= 1 else 200
    scenes = ee.ImageCollection(CLOUD_PROBABILITY).filterBounds(area).filterDate(start, end)
    heat = ee.ImageCollection(SURFACE_TEMPERATURE).filterDate(start, end).select("LST_Day_1km")

    def cloudy(image: Any) -> Any:
        share = image.gte(CLOUDY_PERCENT).reduceRegion(ee.Reducer.mean(), area, scale)
        return ee.Feature(None, {"time": image.date().millis(), "cloudy": share.get("probability")})

    def warmth(month: Any) -> Any:
        image = heat.filter(ee.Filter.calendarRange(month, month, "month")).mean()
        around = area.buffer(AROUND_MODIS_M)
        return ee.Feature(None, image.reduceRegion(ee.Reducer.mean(), around, 1000))

    pairs = ee.FeatureCollection(scenes.map(cloudy)).reduceColumns(
        ee.Reducer.toList(2), ["time", "cloudy"]
    )
    months = ee.FeatureCollection(ee.List.sequence(1, 12).map(warmth))
    with ThreadPoolExecutor(max_workers=2) as pool:
        clouds = pool.submit(_call, pairs.getInfo)
        answer = _call(months.getInfo)
        views, share = monthly_clouds(clouds.result()["list"])
    kelvin = [item["properties"].get("LST_Day_1km") for item in answer["features"]]
    return Seasons(
        year=year,
        views=views,
        cloudy_share=share,
        surface_temperature_c=[
            None if value is None else round(value * MODIS_STEP - KELVIN, 1) for value in kelvin
        ],
    )


def monthly_clouds(pairs: list[tuple[float, float]]) -> tuple[list[int], list[float | None]]:
    """Neighbouring tiles repeat the same view, so each day counts once, with their mean."""
    days: dict[datetime.date, list[float]] = {}
    for moment, cloudy in pairs:
        day = datetime.datetime.fromtimestamp(moment / 1000, datetime.UTC).date()
        days.setdefault(day, []).append(cloudy)
    months: list[list[float]] = [[] for _ in range(12)]
    for day, values in days.items():
        months[day.month - 1].append(float(np.mean(values)))
    share = [round(float(np.mean(values)), 3) if values else None for values in months]
    return [len(values) for values in months], share


def fetch_land_cover(bbox: BBox) -> list[LandCover]:
    """Area of each kind of ground, and the part of it that is not steep."""
    area = _rectangle(bbox)
    cover = ee.ImageCollection(LAND_COVER).first().select("Map")
    tiles = ee.ImageCollection(TERRAIN).filterBounds(area).select("DEM")
    # A mosaic forgets its pixel size, and the slope depends on it.
    ground = tiles.mosaic().setDefaultProjection(tiles.first().projection())
    gentle = ee.Terrain.slope(ground).lte(GENTLE_DEGREES).unmask(0)
    size = ee.Image.pixelArea()
    image = size.addBands(size.multiply(gentle)).addBands(cover)
    reducer = ee.Reducer.sum().repeat(2).group(groupField=2, groupName="code")
    scale = 10 if bbox.area_km2 <= 10 else 20
    answer = _call(image.reduceRegion(reducer, area, scale, maxPixels=10**8).getInfo)
    found = [
        LandCover(
            code=group["code"],
            name=COVER_NAMES.get(group["code"], "Other"),
            area_km2=round(group["sum"][0] / 1e6, 4),
            gentle_km2=round(group["sum"][1] / 1e6, 4),
        )
        for group in answer["groups"]
    ]
    return sorted(found, key=lambda item: -item.area_km2)
