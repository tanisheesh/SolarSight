from collections.abc import Iterator
from dataclasses import replace

import httpx
import numpy as np
import pytest
from conftest import TOWN, FakeSources
from fastapi.testclient import TestClient

from solarsight.api.app import app, get_client, get_limit, get_place_limit, get_sources
from solarsight.api.limits import HourlyLimit
from solarsight.models import BBox
from solarsight.raster import Grid, Raster
from solarsight.settings import Settings, get_settings
from solarsight.sources.earth_engine import Sky
from solarsight.sources.http import JsonClient

AREA = {"west": TOWN.west, "south": TOWN.south, "east": TOWN.east, "north": TOWN.north}
KEY = "PRIVATE-KEY-TEXT"


def use(
    sources: FakeSources | None = None,
    allowed: int = 50,
    key: str = KEY,
    body: object = None,
    vercel: bool = False,
) -> None:
    transport = httpx.MockTransport(lambda _: httpx.Response(200, json=body))
    limit, place_limit = HourlyLimit(allowed), HourlyLimit(allowed)
    app.dependency_overrides = {
        get_settings: lambda: Settings(
            _env_file=None,
            gee_project_id="secret-project",
            gee_service_account_key=key,
            vercel=vercel,
        ),
        get_sources: lambda: sources or FakeSources(),
        get_limit: lambda: limit,
        get_place_limit: lambda: place_limit,
        get_client: lambda: JsonClient("test", 5, transport=transport, pause=0),
    }


@pytest.fixture
def api() -> Iterator[TestClient]:
    use()
    with TestClient(app, raise_server_exceptions=False) as client:
        yield client
    app.dependency_overrides = {}


def test_health(api: TestClient) -> None:
    good = api.get("/api/health")
    assert (good.status_code, good.json()["status"]) == (200, "ok")
    assert "no-store" in good.headers["cache-control"]
    assert good.json()["uptime_seconds"] >= 0
    use(key="")
    bad = api.get("/api/health")
    assert (bad.status_code, bad.json()["status"]) == (503, "degraded")


def test_analysis(api: TestClient) -> None:
    answer = api.get("/api/analyze", params=AREA)
    assert answer.status_code == 200
    assert answer.json()["totals"]["buildings"] == 3
    assert "s-maxage" in answer.headers["cache-control"]


def test_an_incomplete_analysis_is_not_cached(api: TestClient) -> None:
    use(FakeSources(("heights",)))
    assert api.get("/api/analyze", params=AREA).headers["cache-control"] == "no-store"


@pytest.mark.parametrize(
    "change",
    [
        {"west": 90},
        {"west": "x"},
        {"north": 89},
        {"east": 80.5},
        {"usable_fraction": 2},
        {"west": "nan"},
        {"year": 2018},
        {"year": 2999},
    ],
)
def test_bad_input(api: TestClient, change: dict[str, object]) -> None:
    answer = api.get("/api/analyze", params={**AREA, **change})
    assert answer.status_code == 400
    assert answer.json()["error"]


def test_land(api: TestClient) -> None:
    answer = api.get("/api/land", params={**AREA, "year": 2024})
    assert answer.status_code == 200
    assert answer.json()["cover"][0]["name"] == "Bare ground"
    assert answer.json()["seasons"]["year"] == 2024
    assert "s-maxage" in answer.headers["cache-control"]
    assert api.get("/api/land", params={**AREA, "east": 85}).status_code == 400
    use(FakeSources(("land_cover",)), allowed=1)
    assert api.get("/api/land", params=AREA).headers["cache-control"] == "no-store"
    assert api.get("/api/land", params=AREA).status_code == 429


def test_no_building_and_broken_source(api: TestClient) -> None:
    empty = FakeSources()
    empty.on_map, empty.seen = [], []
    use(empty)
    assert api.get("/api/analyze", params=AREA).status_code == 404
    use(FakeSources(("weather",)))
    assert api.get("/api/analyze", params=AREA).status_code == 502


def test_limit(api: TestClient) -> None:
    use(allowed=1)
    assert api.get("/api/analyze", params=AREA).status_code == 200
    blocked = api.get("/api/analyze", params=AREA)
    assert blocked.status_code == 429
    assert int(blocked.headers["retry-after"]) > 0


@pytest.mark.parametrize(("vercel", "statuses"), [(True, [200, 200]), (False, [200, 429])])
def test_the_address_header_counts_only_on_vercel(
    api: TestClient, vercel: bool, statuses: list[int]
) -> None:
    use(allowed=1, vercel=vercel)
    answers = [
        api.get("/api/analyze", params=AREA, headers={"x-vercel-forwarded-for": address})
        for address in ("192.0.2.1", "192.0.2.2")
    ]
    assert [answer.status_code for answer in answers] == statuses


def test_a_sky_without_a_clear_view_is_still_an_answer(api: TestClient) -> None:
    class Overcast(FakeSources):
        def sky(self, bbox: BBox, grid: Grid, year: int) -> Sky:
            sky = super().sky(bbox, grid, year)
            return replace(sky, ndvi=Raster(grid, np.full_like(sky.ndvi.values, np.nan)))

    use(Overcast())
    answer = api.get("/api/analyze", params=AREA)
    assert answer.status_code == 200
    assert answer.json()["sky"]["ndvi"] is None
    assert answer.json()["sky"]["cloud_frequency"] == 0.4


def test_a_crash_shows_no_details(api: TestClient) -> None:
    class Crashing(FakeSources):
        def weather(self, latitude: float, longitude: float, year: int) -> object:  # type: ignore[override]
            raise RuntimeError(KEY)

    use(Crashing())
    answer = api.get("/api/analyze", params=AREA)
    assert answer.status_code == 500
    assert KEY not in answer.text


def test_places(api: TestClient) -> None:
    use(body=[{"display_name": "Chennai, India", "lat": "13.08", "lon": "80.27", "x": 1}])
    assert api.get("/api/places", params={"q": "chennai"}).json() == [
        {"name": "Chennai, India", "latitude": 13.08, "longitude": 80.27}
    ]
    assert api.get("/api/places", params={"q": "c"}).status_code == 400


def test_places_with_the_same_name_are_listed_once(api: TestClient) -> None:
    first = {"display_name": "Koregaon Park, Pune", "lat": "18.5366", "lon": "73.8933"}
    second = {**first, "lat": "18.5390"}
    use(body=[first, second, {**first, "display_name": "Pune, India"}])
    places = api.get("/api/places", params={"q": "koregaon park"}).json()
    assert [place["name"] for place in places] == ["Koregaon Park, Pune", "Pune, India"]
    assert places[0]["latitude"] == 18.5366


def test_docs_list_the_routes(api: TestClient) -> None:
    paths = api.get("/api/openapi.json").json()["paths"]
    assert set(paths) == {"/api/health", "/api/analyze", "/api/land", "/api/places"}
    assert api.get("/api/docs").status_code == 200


def test_the_hour_moves_on() -> None:
    now = [0.0]
    limit = HourlyLimit(2, clock=lambda: now[0])
    assert [limit.seconds_to_wait("a") for _ in range(3)] == [0, 0, 3601]
    assert limit.seconds_to_wait("b") == 0
    now[0] = 3600
    assert limit.seconds_to_wait("a") == 0
