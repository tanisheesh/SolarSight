"""FastAPI application. Routes check the input and call the pipeline, nothing else."""

import datetime
import logging
import time
from functools import lru_cache
from typing import Annotated, Any, Literal

from fastapi import Depends, FastAPI, Query, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ValidationError

from solarsight import __version__
from solarsight.api.limits import HourlyLimit
from solarsight.errors import InvalidInputError, NoBuildingsError, SolarSightError
from solarsight.land import analyse_land, check_land
from solarsight.models import Analysis, BBox, LandAnalysis, PanelAssumptions
from solarsight.pipeline import FIRST_YEAR, LiveSources, Sources, analyse, check_area
from solarsight.settings import Settings, get_settings
from solarsight.sources.http import JsonClient
from solarsight.sources.places import Place, find_places

log = logging.getLogger("solarsight")

STARTED = time.monotonic()
DAY_CACHE = "public, max-age=3600, s-maxage=86400"

app = FastAPI(
    title="SolarSight API",
    version=__version__,
    description=(
        "Ranks the rooftops of a small area by the solar energy they can produce, from "
        "OpenStreetMap, Google Open Buildings, Sentinel-2 and NASA POWER. No key is needed."
    ),
    contact={"name": "Tanish Poddar", "url": "https://tanisheesh.in"},
    license_info={
        "name": "GPL-3.0-or-later",
        "url": "https://www.gnu.org/licenses/gpl-3.0.html",
    },
    docs_url="/api/docs",
    redoc_url=None,
    openapi_url="/api/openapi.json",
)


class Problem(BaseModel):
    error: str


class Health(BaseModel):
    status: Literal["ok", "degraded"]
    service: str
    version: str
    uptime_seconds: int
    timestamp: datetime.datetime
    checks: dict[str, Literal["ok", "missing"]]


@lru_cache
def get_client() -> JsonClient:
    settings = get_settings()
    return JsonClient(settings.http_user_agent, settings.http_timeout_seconds, attempts=2)


@lru_cache
def get_limit() -> HourlyLimit:
    return HourlyLimit(get_settings().analyses_per_hour)


@lru_cache
def get_place_limit() -> HourlyLimit:
    return HourlyLimit(get_settings().analyses_per_hour * 5)


def get_sources(
    settings: Annotated[Settings, Depends(get_settings)],
    client: Annotated[JsonClient, Depends(get_client)],
) -> Sources:
    return LiveSources(settings, client)


class TooManyRequestsError(Exception):
    def __init__(self, wait: int) -> None:
        self.wait = wait


def visitor(request: Request, settings: Annotated[Settings, Depends(get_settings)]) -> str:
    """Vercel overwrites this header, so a visitor cannot set it. On another host they could."""
    address = request.headers.get("x-vercel-forwarded-for") if settings.vercel else None
    return address or (request.client.host if request.client else "unknown")


def _problem(status: int, message: str, headers: dict[str, str] | None = None) -> JSONResponse:
    return JSONResponse(
        {"error": message}, status, {"Cache-Control": "no-store", **(headers or {})}
    )


@app.exception_handler(TooManyRequestsError)
async def too_many(_: Request, error: TooManyRequestsError) -> JSONResponse:
    minutes = -(-error.wait // 60)
    message = f"That was a lot of requests. Please try again in {minutes} min."
    return _problem(429, message, {"Retry-After": str(error.wait)})


@app.exception_handler(SolarSightError)
async def known_problem(_: Request, error: SolarSightError) -> JSONResponse:
    status = 404 if isinstance(error, NoBuildingsError) else 502
    return _problem(400 if isinstance(error, InvalidInputError) else status, str(error))


@app.exception_handler(RequestValidationError)
async def invalid(_: Request, error: RequestValidationError) -> JSONResponse:
    first = error.errors()[0]
    field = ".".join(str(part) for part in first["loc"] if part != "query")
    return _problem(400, f"{field}: {first['msg']}")


@app.exception_handler(Exception)
async def unknown_problem(_: Request, error: Exception) -> JSONResponse:
    log.error("unexpected error", exc_info=error)
    return _problem(500, "Something went wrong on our side. Please try again.")


PROBLEMS: dict[int | str, dict[str, Any]] = {
    400: {"model": Problem, "description": "The input is not valid"},
    429: {"model": Problem, "description": "Too many requests in the last hour"},
    502: {"model": Problem, "description": "A data source did not answer"},
}


@app.get("/api/health", tags=["Health"])
def health(settings: Annotated[Settings, Depends(get_settings)], response: Response) -> Health:
    """Is the service running with everything it needs? It does not call the data sources."""
    ready = settings.has_earth_engine
    response.headers["Cache-Control"] = "no-store, max-age=0"
    response.status_code = 200 if ready else 503
    return Health(
        status="ok" if ready else "degraded",
        service="solarsight",
        version=__version__,
        uptime_seconds=int(time.monotonic() - STARTED),
        timestamp=datetime.datetime.now(datetime.UTC),
        checks={"app": "ok", "earth_engine_key": "ok" if ready else "missing"},
    )


def get_bbox(
    west: Annotated[float, Query(ge=-180, le=180)],
    south: Annotated[float, Query(ge=-60, le=66)],
    east: Annotated[float, Query(ge=-180, le=180)],
    north: Annotated[float, Query(ge=-60, le=66)],
) -> BBox:
    try:
        return BBox(west=west, south=south, east=east, north=north)
    except ValidationError as error:
        raise InvalidInputError("West must be left of east, and south below north.") from error


Tilt = Annotated[float | None, Query(ge=0, le=60, description="Degrees. Default: by latitude")]
Year = Annotated[int | None, Query(ge=FIRST_YEAR, description="Default: the last full year")]


@app.get(
    "/api/analyze",
    tags=["Analysis"],
    responses={**PROBLEMS, 404: {"model": Problem, "description": "No building in this area"}},
)
def analyze(
    address: Annotated[str, Depends(visitor)],
    response: Response,
    settings: Annotated[Settings, Depends(get_settings)],
    sources: Annotated[Sources, Depends(get_sources)],
    limit: Annotated[HourlyLimit, Depends(get_limit)],
    bbox: Annotated[BBox, Depends(get_bbox)],
    usable_fraction: Annotated[float, Query(ge=0.1, le=1)] = 0.7,
    tilt: Tilt = None,
    year: Year = None,
) -> Analysis:
    """Find the roofs in an area and rank them by yearly energy. Takes about 10 to 20 seconds."""
    check_area(bbox, settings)
    if wait := limit.seconds_to_wait(address):
        raise TooManyRequestsError(wait)
    panels = PanelAssumptions(usable_fraction=usable_fraction, tilt_degrees=tilt)
    analysis = analyse(bbox, sources, settings, panels, year=year)
    # An answer with a missing source must not stay in the cache for a day.
    response.headers["Cache-Control"] = "no-store" if analysis.warnings else DAY_CACHE
    return analysis


@app.get("/api/land", tags=["Analysis"], responses=PROBLEMS)
def land(
    address: Annotated[str, Depends(visitor)],
    response: Response,
    settings: Annotated[Settings, Depends(get_settings)],
    sources: Annotated[Sources, Depends(get_sources)],
    limit: Annotated[HourlyLimit, Depends(get_limit)],
    bbox: Annotated[BBox, Depends(get_bbox)],
    tilt: Tilt = None,
    year: Year = None,
) -> LandAnalysis:
    """Sunlight on open land, what covers it, and how much of it is not steep."""
    check_land(bbox, settings)
    if wait := limit.seconds_to_wait(address):
        raise TooManyRequestsError(wait)
    analysis = analyse_land(bbox, sources, settings, PanelAssumptions(tilt_degrees=tilt), year=year)
    response.headers["Cache-Control"] = "no-store" if analysis.warnings else DAY_CACHE
    return analysis


@app.get("/api/places", tags=["Places"], responses=PROBLEMS)
def places(
    address: Annotated[str, Depends(visitor)],
    response: Response,
    client: Annotated[JsonClient, Depends(get_client)],
    limit: Annotated[HourlyLimit, Depends(get_place_limit)],
    q: Annotated[str, Query(min_length=2, max_length=120)],
) -> list[Place]:
    """Find a place by its name (OpenStreetMap, through Nominatim and Photon)."""
    if wait := limit.seconds_to_wait(address):
        raise TooManyRequestsError(wait)
    found = find_places(client, q)
    response.headers["Cache-Control"] = DAY_CACHE
    return found
