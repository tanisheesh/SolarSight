"""Sunlight and weather from NASA POWER. No key is needed."""

import datetime
from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd

from solarsight.errors import SourceError
from solarsight.sources.http import JsonClient

SOURCE = "NASA POWER"
BASE = "https://power.larc.nasa.gov/api/temporal"
# Only the total sunlight is used. The direct and diffuse values of NASA POWER do not add up to
# it everywhere (9 % is missing near Chennai), so the split is modelled in solar.py.
HOURLY = {
    "ALLSKY_SFC_SW_DWN": "ghi",
    "T2M": "temperature",
    "WS10M": "wind",
}
MISSING = -900
FIRST_CLIMATE_YEAR = 2001
MAX_MISSING_HOURS = 0.02


@dataclass(frozen=True)
class Weather:
    """One year of hours, and the daily sunlight of every month since 2001."""

    year: int
    hours: pd.DataFrame
    monthly_ghi: pd.DataFrame  # rows: years, columns: 1 to 12, kWh per m2 and day


def last_full_year(today: datetime.date) -> int:
    """NASA needs a few weeks to finish a year, so a new one counts from April."""
    return today.year - (1 if today.month > 3 else 2)


def fetch_weather(client: JsonClient, latitude: float, longitude: float, year: int) -> Weather:
    # The data has cells of about 50 km or more. Rounding makes answers easy to cache.
    place = {"latitude": round(latitude, 2), "longitude": round(longitude, 2)}
    common = {"community": "RE", "format": "JSON", **place}
    hourly = client.get(
        SOURCE,
        f"{BASE}/hourly/point",
        {
            **common,
            "parameters": ",".join(HOURLY),
            "start": f"{year}0101",
            "end": f"{year}1231",
            "time-standard": "UTC",
        },
    )
    monthly = client.get(
        SOURCE,
        f"{BASE}/monthly/point",
        {**common, "parameters": "ALLSKY_SFC_SW_DWN", "start": FIRST_CLIMATE_YEAR, "end": year},
    )
    return Weather(year, parse_hours(hourly), parse_months(monthly))


def _parameters(answer: Any) -> dict[str, dict[str, float]]:
    try:
        parameters = answer["properties"]["parameter"]
    except (KeyError, TypeError) as error:
        raise SourceError(SOURCE, "the answer has no data") from error
    if not isinstance(parameters, dict):
        raise SourceError(SOURCE, "the answer has no data")
    return parameters


def parse_hours(answer: Any) -> pd.DataFrame:
    parameters = _parameters(answer)
    if not set(HOURLY) <= set(parameters):
        raise SourceError(SOURCE, "a weather value is missing in the answer")
    frame = pd.DataFrame({name: parameters[key] for key, name in HOURLY.items()}, dtype=float)
    # A label is the start of the hour. The sun is taken at its middle.
    start = pd.to_datetime(frame.index, format="%Y%m%d%H", utc=True)
    frame.index = start + pd.Timedelta(minutes=30)
    frame = frame.mask(frame < MISSING)
    if frame.isna().any(axis=1).mean() > MAX_MISSING_HOURS:
        raise SourceError(SOURCE, "too many hours are missing for this place")
    frame = frame.interpolate(limit_direction="both")
    frame["ghi"] = frame["ghi"].clip(lower=0)
    return frame


def parse_months(answer: Any) -> pd.DataFrame:
    values = _parameters(answer).get("ALLSKY_SFC_SW_DWN", {})
    rows: dict[int, dict[int, float]] = {}
    for label, value in values.items():
        year, month = int(label[:4]), int(label[4:])
        if month <= 12:  # month 13 is the mean of the year
            rows.setdefault(year, {})[month] = value if value > MISSING else np.nan
    frame = pd.DataFrame.from_dict(rows, orient="index").sort_index()
    if frame.empty or list(frame.columns) != list(range(1, 13)):
        raise SourceError(SOURCE, "the monthly answer is not complete")
    frame = frame.dropna()
    if len(frame) < 10:
        raise SourceError(SOURCE, "fewer than ten full years of sunlight data")
    return frame
