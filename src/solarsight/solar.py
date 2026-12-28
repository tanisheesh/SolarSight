"""Sunlight on tilted panels and the energy that one kilowatt of them makes."""

import math
from dataclasses import dataclass

import numpy as np
import numpy.typing as npt
import pandas as pd
import pvlib

from solarsight.models import Climate, PanelAssumptions
from solarsight.sources.nasa_power import Weather

Array = npt.NDArray[np.float64]

MOUNTING = pvlib.temperature.TEMPERATURE_MODEL_PARAMETERS["sapm"]["open_rack_glass_polymer"]
AZIMUTH_BINS = 72
ELEVATION_BINS = 90
SOLSTICE_DECLINATION = math.radians(23.45)
MONTH_DAYS = [31, 28.25, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
DESIGN_HOUR_ANGLE = math.radians(30)  # two hours from noon


@dataclass(frozen=True)
class SolarYear:
    """A typical year for one unshaded kilowatt.

    `beam_by_month` splits the direct part by where the sun stood (azimuth, elevation). That is all
    the shading model needs, so it never has to go through the hours of every building.
    """

    year: int
    climate_years: str
    tilt: float
    azimuth: float
    row_density: float
    ghi_kwh_m2: float
    plane_kwh_m2: float
    monthly_kwh: Array
    beam_by_month: Array  # month, azimuth, elevation
    sky_by_month: Array
    ground_kwh: float
    low_year_factor: float
    climate: Climate

    @property
    def annual_kwh(self) -> float:
        return float(self.monthly_kwh.sum())

    @property
    def beam_kwh(self) -> Array:
        return np.asarray(self.beam_by_month.sum(axis=0))

    @property
    def sky_kwh(self) -> float:
        return float(self.sky_by_month.sum())


def default_tilt(latitude: float) -> float:
    """About the latitude. At least 10 degrees, so that rain cleans the panels, and at most 20,
    because steep rows on a flat roof catch the wind and shade each other."""
    return float(round(min(max(abs(latitude), 10), 20)))


def row_density(latitude: float, tilt: float) -> float:
    """Panel area per roof area when no row shades the next one from 10 to 14 h in midwinter."""
    phi, beta = math.radians(abs(latitude)), math.radians(tilt)
    sin_elevation = -math.sin(phi) * math.sin(SOLSTICE_DECLINATION) + math.cos(phi) * math.cos(
        SOLSTICE_DECLINATION
    ) * math.cos(DESIGN_HOUR_ANGLE)
    if sin_elevation <= 0.05:
        return 0.3
    elevation = math.asin(sin_elevation)
    cos_azimuth = (sin_elevation * math.sin(phi) + math.sin(SOLSTICE_DECLINATION)) / (
        math.cos(elevation) * math.cos(phi)
    )
    shadow = math.sin(beta) * min(cos_azimuth, 1) / math.tan(elevation)
    return min(max(1 / (math.cos(beta) + shadow), 0.3), 0.95)


def typical_hours(weather: Weather) -> pd.DataFrame:
    """Scale each month, so that it gets the mean sunlight of all years since 2001."""
    hours = weather.hours.copy()
    days = hours.index.normalize().to_series().groupby(hours.index.month).nunique()
    measured = hours.groupby(hours.index.month)["ghi"].sum() / 1000 / days
    factor = (weather.monthly_ghi.mean() / measured).reindex(hours.index.month).to_numpy()
    hours["ghi"] = hours["ghi"] * factor
    return hours


def solar_year(
    weather: Weather, latitude: float, longitude: float, panels: PanelAssumptions
) -> SolarYear:
    hours = typical_hours(weather)
    tilt = default_tilt(latitude) if panels.tilt_degrees is None else panels.tilt_degrees
    azimuth = 180.0 if latitude >= 0 else 0.0

    sun = pvlib.solarposition.get_solarposition(hours.index, latitude, longitude)
    split = pvlib.irradiance.erbs(hours["ghi"], sun["zenith"], hours.index)
    plane = pvlib.irradiance.get_total_irradiance(
        tilt,
        azimuth,
        sun["apparent_zenith"],
        sun["azimuth"],
        split["dni"],
        hours["ghi"],
        split["dhi"],
        dni_extra=pvlib.irradiance.get_extra_radiation(hours.index),
        model="haydavies",
    )
    plane = plane.fillna(0).clip(lower=0)
    total = plane["poa_direct"] + plane["poa_sky_diffuse"] + plane["poa_ground_diffuse"]
    cell = pvlib.temperature.sapm_cell(total, hours["temperature"], hours["wind"], **MOUNTING)
    dc = pvlib.pvsystem.pvwatts_dc(total, cell, 1.0, panels.temperature_coefficient)
    ac = dc.clip(lower=0) * (1 - panels.system_loss) * panels.inverter_efficiency

    per_light = (ac / total.where(total > 0)).fillna(0)
    beam = (per_light * plane["poa_direct"]).to_numpy()
    month = hours.index.month
    yearly = weather.monthly_ghi.mean(axis=1)
    return SolarYear(
        year=weather.year,
        climate_years=f"{weather.monthly_ghi.index[0]}-{weather.monthly_ghi.index[-1]}",
        tilt=tilt,
        azimuth=azimuth,
        row_density=row_density(latitude, tilt),
        ghi_kwh_m2=float(hours["ghi"].sum() / 1000),
        plane_kwh_m2=float(total.sum() / 1000),
        monthly_kwh=ac.groupby(month).sum().to_numpy(),
        beam_by_month=_by_sun_position(
            beam, month.to_numpy(), sun["azimuth"], 90 - sun["apparent_zenith"]
        ),
        sky_by_month=(per_light * plane["poa_sky_diffuse"]).groupby(month).sum().to_numpy(),
        ground_kwh=float((per_light * plane["poa_ground_diffuse"]).sum()),
        low_year_factor=float(yearly.quantile(0.1) / yearly.mean()),
        climate=Climate(
            monthly_ghi_kwh_m2=_rounded(hours["ghi"].groupby(month).sum() / 1000),
            monthly_plane_kwh_m2=_rounded(total.groupby(month).sum() / 1000),
            monthly_temperature_c=_rounded(hours["temperature"].groupby(month).mean()),
            years=[int(label) for label in weather.monthly_ghi.index],
            yearly_ghi_kwh_m2=_rounded((weather.monthly_ghi * MONTH_DAYS).sum(axis=1)),
        ),
    )


def _rounded(values: pd.Series) -> list[float]:
    return [round(float(value), 1) for value in values]


def _by_sun_position(
    energy: Array, month: npt.NDArray[np.int32], azimuth: pd.Series, elevation: pd.Series
) -> Array:
    table = np.zeros((12, AZIMUTH_BINS, ELEVATION_BINS))
    up = elevation.to_numpy() > 0
    column = (azimuth.to_numpy()[up] / (360 / AZIMUTH_BINS)).astype(int) % AZIMUTH_BINS
    row = np.minimum(elevation.to_numpy()[up].astype(int), ELEVATION_BINS - 1)
    np.add.at(table, (month[up] - 1, column, row), energy[up])
    return table
