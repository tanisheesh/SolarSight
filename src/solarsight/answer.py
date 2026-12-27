"""The parts of an answer: rounded summaries, and the roofs as GeoJSON."""

from typing import Any

import geopandas as gpd
import numpy as np
import shapely

from solarsight.models import SkySummary, SolarSummary, Totals
from solarsight.raster import Raster
from solarsight.solar import SolarYear
from solarsight.sources.earth_engine import Sky


def solar_summary(solar: SolarYear) -> SolarSummary:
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


def sky_summary(sky: Sky | None, year: int) -> SkySummary | None:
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


def totals_of(roofs: gpd.GeoDataFrame) -> Totals:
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
