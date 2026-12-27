"""Find a place by name with Nominatim (OpenStreetMap)."""

from pydantic import BaseModel

from solarsight.sources.http import JsonClient

SOURCE = "Place search"
URL = "https://nominatim.openstreetmap.org/search"


class Place(BaseModel):
    name: str
    latitude: float
    longitude: float


def find_places(client: JsonClient, text: str) -> list[Place]:
    answer = client.get(SOURCE, URL, {"q": text, "format": "jsonv2", "limit": 5})
    places: dict[str, Place] = {}
    for item in answer:
        # A district and its centre point have the same name. The first one is the better match.
        place = Place(name=item["display_name"], latitude=item["lat"], longitude=item["lon"])
        places.setdefault(place.name, place)
    return list(places.values())
