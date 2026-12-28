"""Find a place by name in OpenStreetMap, with Nominatim and then with Photon."""

from collections.abc import Callable
from typing import Any

from pydantic import BaseModel, ValidationError

from solarsight.errors import SourceError
from solarsight.sources.http import JsonClient

SOURCE = "Place search"
NOMINATIM = "https://nominatim.openstreetmap.org/search"
PHOTON = "https://photon.komoot.io/api/"
LIMIT = 5
NAME_PARTS = ("name", "district", "city", "county", "state", "country")


class Place(BaseModel):
    name: str
    latitude: float
    longitude: float


def find_places(client: JsonClient, text: str) -> list[Place]:
    """Nominatim needs the exact spelling. Photon also finds similar names, so it comes second."""
    exact = client.get(SOURCE, NOMINATIM, {"q": text, "format": "jsonv2", "limit": LIMIT})
    if exact:
        return _unique(exact, _from_nominatim)
    # Photon finds nothing when a suburb is named with the big city next to it.
    for query in dict.fromkeys((text, text.split(",")[0].strip())):
        if len(query) < 2:
            continue
        similar = client.get(SOURCE, PHOTON, {"q": query, "limit": LIMIT, "lang": "en"})
        if not isinstance(similar, dict):
            raise SourceError(SOURCE, "the answer has an unknown form")
        if places := _unique(similar.get("features", []), _from_photon):
            return places
    return []


def _from_nominatim(item: Any) -> Place:
    return Place(name=item["display_name"], latitude=item["lat"], longitude=item["lon"])


def _from_photon(item: Any) -> Place:
    parts = [item["properties"].get(part) for part in NAME_PARTS]
    longitude, latitude = item["geometry"]["coordinates"]
    name = ", ".join(dict.fromkeys(part for part in parts if part))
    return Place(name=name, latitude=latitude, longitude=longitude)


def _unique(items: Any, read: Callable[[Any], Place]) -> list[Place]:
    places: dict[str, Place] = {}
    try:
        for item in items:
            # A district and its centre point have the same name. The first is the better match.
            place = read(item)
            places.setdefault(place.name, place)
    except (KeyError, TypeError, ValueError, ValidationError) as error:
        raise SourceError(SOURCE, "the answer has an unknown form") from error
    return list(places.values())
