"""An invented town with a simple sun, so that no test needs the network."""

import datetime

import numpy as np
import pandas as pd
import pvlib
import pytest
import shapely

from solarsight.errors import SourceError
from solarsight.models import Analysis, BBox, LandCover, PanelAssumptions, Seasons
from solarsight.pipeline import analyse
from solarsight.raster import Grid, Raster
from solarsight.settings import Settings
from solarsight.solar import SolarYear, solar_year
from solarsight.sources.earth_engine import Sky
from solarsight.sources.nasa_power import Weather
from solarsight.sources.osm import Footprint

TOWN = BBox(west=80.040, south=12.820, east=80.044, north=12.824)
TODAY = datetime.date(2026, 12, 27)
DEGREE = 1 / 111_320


def make_weather(latitude: float, longitude: float, year: int = 2025) -> Weather:
    hours = pd.date_range(f"{year}-01-01 00:30", f"{year}-12-31 23:30", freq="h", tz="UTC")
    sun = pvlib.solarposition.get_solarposition(hours, latitude, longitude)
    height = np.cos(np.radians(sun["zenith"])).clip(lower=0)
    frame = pd.DataFrame({"ghi": 750 * height, "temperature": 28.0, "wind": 2.0}, index=hours)
    daily = frame["ghi"].groupby([hours.month, hours.date]).sum().groupby(level=0).mean() / 1000
    months = pd.DataFrame([daily * factor for factor in np.linspace(0.95, 1.05, 11)])
    months.index = pd.Index(range(year - 10, year + 1))
    return Weather(year, frame, months)


def square(east_m: float, north_m: float, size_m: float) -> shapely.Polygon:
    """A square roof. The position is counted from the south-west corner of the town."""
    x, y = TOWN.west + east_m * DEGREE / 0.975, TOWN.south + north_m * DEGREE
    return shapely.box(x, y, x + size_m * DEGREE / 0.975, y + size_m * DEGREE)


class FakeSources:
    has_satellite = True

    def __init__(self, broken: tuple[str, ...] = ()) -> None:
        self.broken = broken
        self.on_map = [
            Footprint("way/1", "OpenStreetMap", square(100, 100, 30), "School", 6),
            Footprint("way/2", "OpenStreetMap", square(100, 60, 20), "=Tower", 40),
        ]
        self.seen = [
            Footprint("CODE+1", "Google Open Buildings", square(101, 101, 29)),
            Footprint("CODE+2", "Google Open Buildings", square(300, 300, 10)),
        ]

    def _check(self, name: str) -> None:
        if name in self.broken:
            raise SourceError(name, "no answer")

    def mapped(self, bbox: BBox) -> list[Footprint]:
        self._check("mapped")
        return self.on_map

    def detected(self, bbox: BBox) -> list[Footprint]:
        self._check("detected")
        return self.seen

    def heights(self, bbox: BBox, grid: Grid) -> Raster:
        self._check("heights")
        return Raster(grid, np.full((grid.rows, grid.columns), 5.0))

    def sky(self, bbox: BBox, grid: Grid, year: int) -> Sky:
        self._check("sky")
        shape = (grid.rows, grid.columns)
        return Sky(70, Raster(grid, np.full(shape, 0.4)), Raster(grid, np.full(shape, 0.3)))

    def seasons(self, bbox: BBox, year: int) -> Seasons:
        self._check("seasons")
        clouds: list[float | None] = [0.4] * 11
        return Seasons(
            year=year,
            views=[6] * 11 + [0],
            cloudy_share=[*clouds, None],
            surface_temperature_c=[30.0] * 12,
        )

    def land_cover(self, bbox: BBox) -> list[LandCover]:
        self._check("land_cover")
        size = bbox.area_km2 / 2
        return [
            LandCover(code=60, name="Bare ground", area_km2=size, gentle_km2=size),
            LandCover(code=80, name="Water", area_km2=size, gentle_km2=size),
        ]

    def weather(self, latitude: float, longitude: float, year: int) -> Weather:
        self._check("weather")
        return make_weather(latitude, longitude, year)


@pytest.fixture
def settings() -> Settings:
    return Settings(_env_file=None)


@pytest.fixture(scope="session")
def sun() -> SolarYear:
    return solar_year(make_weather(12.8, 80.0), 12.8, 80.0, PanelAssumptions())


@pytest.fixture(scope="session")
def town() -> Analysis:
    return analyse(TOWN, FakeSources(), Settings(_env_file=None), today=TODAY)
