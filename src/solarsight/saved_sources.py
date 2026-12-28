"""Sources that ask the network only once per area. The study uses them."""

from dataclasses import replace
from typing import Any

from solarsight.models import BBox, LandCover, Seasons
from solarsight.pipeline import LiveSources
from solarsight.raster import Grid, Raster
from solarsight.sources.earth_engine import Sky
from solarsight.sources.nasa_power import Weather
from solarsight.sources.osm import Footprint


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

    def seasons(self, bbox: BBox, year: int) -> Seasons:
        seasons: Seasons = self._once("seasons", bbox, year)
        return seasons

    def land_cover(self, bbox: BBox) -> list[LandCover]:
        return list(self._once("land_cover", bbox))

    def weather(self, latitude: float, longitude: float, year: int) -> Weather:
        weather: Weather = self._once("weather", latitude, longitude, year)
        return weather
