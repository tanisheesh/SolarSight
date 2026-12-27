"""Inputs and outputs of an analysis, checked at the boundary."""

import math
from typing import Annotated, Any, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

KM_PER_DEGREE = 111.32

Fraction = Annotated[float, Field(ge=0, le=1)]


class Frozen(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class BBox(Frozen):
    """An area in degrees. The order is always west, south, east, north."""

    west: float = Field(ge=-180, le=180)
    south: float = Field(ge=-60, le=66)
    east: float = Field(ge=-180, le=180)
    north: float = Field(ge=-60, le=66)

    @model_validator(mode="after")
    def check_order(self) -> Self:
        if self.west >= self.east or self.south >= self.north:
            raise ValueError("west must be smaller than east, and south smaller than north")
        return self

    @property
    def center(self) -> tuple[float, float]:
        """Latitude and longitude of the middle."""
        return (self.south + self.north) / 2, (self.west + self.east) / 2

    @property
    def area_km2(self) -> float:
        latitude, _ = self.center
        width = (self.east - self.west) * KM_PER_DEGREE * math.cos(math.radians(latitude))
        return width * (self.north - self.south) * KM_PER_DEGREE

    @property
    def utm_epsg(self) -> int:
        """The metric projection of the middle. Areas are true to about 0.1 %."""
        latitude, longitude = self.center
        zone = min(int((longitude + 180) // 6) + 1, 60)
        return (32600 if latitude >= 0 else 32700) + zone

    def as_tuple(self) -> tuple[float, float, float, float]:
        return self.west, self.south, self.east, self.north

    def padded(self, meters: float) -> "BBox":
        latitude, _ = self.center
        dy = meters / 1000 / KM_PER_DEGREE
        dx = dy / math.cos(math.radians(latitude))
        return BBox(
            west=max(self.west - dx, -180),
            south=max(self.south - dy, -60),
            east=min(self.east + dx, 180),
            north=min(self.north + dy, 66),
        )


class PanelAssumptions(Frozen):
    """Everything about the panels that satellite data cannot tell."""

    usable_fraction: Fraction = 0.7
    module_watts: float = Field(350, ge=50, le=1000)
    module_area_m2: float = Field(1.7, ge=0.3, le=4)
    tilt_degrees: float | None = Field(None, ge=0, le=60)
    # PVWatts assumes 14 % with 3 % shading in it. Shading is modelled here, so it is left out.
    system_loss: Fraction = 0.113
    inverter_efficiency: Fraction = 0.96
    temperature_coefficient: float = Field(-0.0035, ge=-0.01, le=0)


class MoneyAssumptions(Frozen):
    """Prices in Indian rupees. They change by state and year, so every one can be set."""

    cost_per_kw: float = Field(50_000, gt=0)
    tariff_per_kwh: float = Field(8, gt=0)
    maintenance_fraction: Fraction = 0.01
    degradation_per_year: Fraction = 0.005
    lifetime_years: int = Field(25, ge=1, le=40)
    co2_kg_per_kwh: float = Field(0.71, ge=0, le=2)


class SolarSummary(Frozen):
    weather_year: int
    climate_years: str
    ghi_kwh_m2: float
    plane_kwh_m2: float
    tilt_degrees: float
    azimuth_degrees: float
    row_density: float
    yield_kwh_per_kw: float
    monthly_yield_kwh_per_kw: list[float] = Field(min_length=12, max_length=12)
    low_year_factor: float


class SkySummary(Frozen):
    year: int
    scenes: int
    cloud_frequency: float | None
    ndvi: float | None


class Totals(Frozen):
    buildings: int
    roof_area_m2: float
    usable_area_m2: float
    panels: int
    capacity_kw: float
    annual_kwh: float
    shading_loss: float
    without_height: int


class Analysis(Frozen):
    """One finished analysis. `buildings` is a GeoJSON FeatureCollection, best roof first."""

    bbox: BBox
    area_km2: float
    generated_on: str
    panels: PanelAssumptions
    solar: SolarSummary
    sky: SkySummary | None
    totals: Totals
    footprint_sources: dict[str, int]
    buildings_left_out: int
    warnings: list[str]
    seconds: dict[str, float]
    buildings: dict[str, Any]
