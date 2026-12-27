"""Google Earth Engine: Open Buildings footprints and heights, and Sentinel-2 clouds."""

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
from solarsight.models import BBox
from solarsight.raster import Grid, Raster
from solarsight.settings import Settings
from solarsight.sources.osm import Footprint, clean

SOURCE = "Google Earth Engine"
OPEN_BUILDINGS = "Google Open Buildings"
FOOTPRINTS = "GOOGLE/Research/open-buildings/v3/polygons"
HEIGHTS = "GOOGLE/Research/open-buildings-temporal/v1"
SENTINEL2 = "COPERNICUS/S2_SR_HARMONIZED"
CLOUD_PROBABILITY = "COPERNICUS/S2_CLOUD_PROBABILITY"

HEIGHT_YEAR = 2023  # the last year of the height data
HEIGHT_SCALE_M = 4
SENTINEL_SCALE_M = 10
MIN_CONFIDENCE = 0.7
MAX_FEATURES = 5000  # the most that one Earth Engine answer can hold
CLOUDY_PERCENT = 40  # the threshold of the published method
CLEAR_SCENE_PERCENT = 30
MILLISECONDS_PER_DAY = 86_400_000

_lock = threading.Lock()
_ready_for = ""


@dataclass(frozen=True)
class Sky:
    """What Sentinel-2 saw in one year."""

    scenes: int
    cloud_frequency: Raster
    ndvi: Raster


def connect(settings: Settings) -> None:
    """Sign in once per process."""
    global _ready_for
    with _lock:
        if _ready_for == settings.gee_project_id:
            return
        key = settings.service_account()
        credentials = ee.ServiceAccountCredentials(key["client_email"], key_data=json.dumps(key))
        _call(lambda: ee.Initialize(credentials, project=settings.gee_project_id))
        _ready_for = settings.gee_project_id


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
