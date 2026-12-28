"""Open land: its sunlight, and how much of the ground is free and not steep.

How many panels stand on it depends on the plan of the owner, so the website works that out.
"""

import datetime
from concurrent.futures import ThreadPoolExecutor

from solarsight.answer import solar_summary
from solarsight.errors import InvalidInputError
from solarsight.models import BBox, LandAnalysis, PanelAssumptions
from solarsight.pipeline import Answers, Sources, check_year
from solarsight.settings import Settings
from solarsight.solar import solar_year


def check_land(bbox: BBox, settings: Settings) -> None:
    if bbox.area_km2 > settings.max_land_km2:
        raise InvalidInputError(
            f"The area has {bbox.area_km2:.0f} km2. At most {settings.max_land_km2:g} km2 of land "
            "can be analysed at once."
        )


def analyse_land(
    bbox: BBox,
    sources: Sources,
    settings: Settings,
    panels: PanelAssumptions | None = None,
    today: datetime.date | None = None,
    year: int | None = None,
) -> LandAnalysis:
    check_land(bbox, settings)
    panels = panels or PanelAssumptions()
    today = today or datetime.datetime.now(datetime.UTC).date()
    chosen = check_year(year, today)
    latitude, longitude = bbox.center
    answers = Answers([], {})
    with ThreadPoolExecutor(max_workers=3) as pool:
        weather = pool.submit(sources.weather, latitude, longitude, chosen)
        cover = seasons = None
        if sources.has_satellite:
            cover = pool.submit(sources.land_cover, bbox)
            seasons = pool.submit(sources.seasons, bbox, chosen)
        else:
            answers.warnings.append("Google Earth Engine is not set up. Land data are missing.")
    solar = solar_year(weather.result(), latitude, longitude, panels)
    return LandAnalysis(
        bbox=bbox,
        area_km2=round(bbox.area_km2, 3),
        generated_on=today.isoformat(),
        panels=panels,
        solar=solar_summary(solar),
        climate=solar.climate,
        seasons=answers.optional(seasons, None, "The months have no cloud and heat data."),
        cover=answers.optional(cover, [], "It is unknown what covers the ground."),
        warnings=answers.warnings,
    )
