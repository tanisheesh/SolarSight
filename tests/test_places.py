"""The place search asks a second service when the exact name is unknown."""

from collections.abc import Callable

import httpx
import pytest

from solarsight.errors import SourceError
from solarsight.sources.http import JsonClient
from solarsight.sources.places import find_places

CAMPUS = {
    "geometry": {"coordinates": [80.03, 12.808]},
    "properties": {"name": "Kattangulathur", "state": "Tamil Nadu", "country": "India"},
}


def client(answer: Callable[[httpx.Request], object]) -> JsonClient:
    transport = httpx.MockTransport(lambda request: httpx.Response(200, json=answer(request)))
    return JsonClient("test", 5, transport=transport, pause=0)


def test_a_similar_name_is_found_without_the_city() -> None:
    asked = []

    def answer(request: httpx.Request) -> object:
        asked.append((request.url.host, request.url.params["q"]))
        if "photon" not in request.url.host:
            return []
        return {"features": [CAMPUS] if request.url.params["q"] == "Kattankulathur" else []}

    places = find_places(client(answer), "Kattankulathur, Chennai")
    assert [(p.name, p.latitude, p.longitude) for p in places] == [
        ("Kattangulathur, Tamil Nadu, India", 12.808, 80.03)
    ]
    assert asked == [
        ("nominatim.openstreetmap.org", "Kattankulathur, Chennai"),
        ("photon.komoot.io", "Kattankulathur, Chennai"),
        ("photon.komoot.io", "Kattankulathur"),
    ]


def test_an_exact_name_needs_one_request() -> None:
    asked = []

    def answer(request: httpx.Request) -> object:
        asked.append(request.url.host)
        return [{"display_name": "Pune, India", "lat": "18.5", "lon": "73.8"}]

    assert find_places(client(answer), "Pune")[0].name == "Pune, India"
    assert asked == ["nominatim.openstreetmap.org"]


def test_an_unknown_name_gives_no_place() -> None:
    empty = client(lambda request: {"features": []} if "photon" in request.url.host else [])
    assert find_places(empty, "xqzvv") == []


@pytest.mark.parametrize("odd", [[{"lat": 1}], [3], {"error": "busy"}])
def test_an_unknown_first_answer_is_an_error(odd: object) -> None:
    with pytest.raises(SourceError):
        find_places(client(lambda _: odd), "Pune")


@pytest.mark.parametrize("odd", [[3], {"features": [{"geometry": {}}]}, {"features": 3}])
def test_an_unknown_second_answer_is_an_error(odd: object) -> None:
    with pytest.raises(SourceError):
        find_places(client(lambda request: odd if "photon" in request.url.host else []), "Pune")
