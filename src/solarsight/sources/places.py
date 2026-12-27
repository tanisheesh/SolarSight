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
    return [
        Place(name=item["display_name"], latitude=float(item["lat"]), longitude=float(item["lon"]))
        for item in answer
    ]
