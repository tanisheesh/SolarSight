"""Building footprints from OpenStreetMap through the Overpass API."""

import re
from dataclasses import dataclass
from typing import Any

import shapely
from shapely.geometry import MultiPolygon, Polygon
from shapely.geometry.base import BaseGeometry
from shapely.ops import polygonize, unary_union

from solarsight.errors import SourceError
from solarsight.models import BBox
from solarsight.sources.http import JsonClient

SOURCE = "OpenStreetMap"
SERVERS = (
    "https://overpass-api.de/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
)
METERS_PER_LEVEL = 3.0
# Structures without a roof that could carry panels.
SKIPPED_TYPES = {"roof", "ruins", "construction", "no", "tent"}


@dataclass(frozen=True)
class Footprint:
    """A building outline in degrees."""

    source_id: str
    source: str
    outline: BaseGeometry
    name: str = ""
    height_m: float | None = None


def fetch_footprints(client: JsonClient, bbox: BBox) -> list[Footprint]:
    area = f"{bbox.south},{bbox.west},{bbox.north},{bbox.east}"
    query = (
        "[out:json][timeout:30];"
        f'(way["building"]({area});relation["building"]["type"="multipolygon"]({area}););'
        "out tags geom;"
    )
    return parse_footprints(_ask(client, query))


def _ask(client: JsonClient, query: str) -> Any:
    for server in SERVERS[:-1]:
        try:
            return _complete(client.post_form(SOURCE, server, {"data": query}))
        except SourceError:
            continue
    return _complete(client.post_form(SOURCE, SERVERS[-1], {"data": query}))


def _complete(answer: Any) -> dict[str, Any]:
    """Overpass answers with status 200 and a remark when it stops halfway."""
    if not isinstance(answer, dict) or not isinstance(answer.get("elements"), list):
        raise SourceError(SOURCE, "the answer has no list of buildings")
    if "error" in str(answer.get("remark", "")):
        raise SourceError(SOURCE, "the server stopped before it was done")
    return answer


def parse_footprints(answer: dict[str, Any]) -> list[Footprint]:
    footprints = []
    for element in answer["elements"]:
        tags = element.get("tags", {})
        if tags.get("building") in SKIPPED_TYPES:
            continue
        outline = _way(element) if element.get("type") == "way" else _relation(element)
        if outline is None or outline.is_empty:
            continue
        footprints.append(
            Footprint(
                source_id=f"{element['type']}/{element['id']}",
                source=SOURCE,
                outline=outline,
                name=tags.get("name", ""),
                height_m=parse_height(tags),
            )
        )
    return footprints


def parse_height(tags: dict[str, str]) -> float | None:
    """Read `height` ("12", "12 m") or count `building:levels`."""
    for key, factor in (("height", 1.0), ("building:levels", METERS_PER_LEVEL)):
        match = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*(?:m)?\s*", tags.get(key, ""))
        if match and 0 < float(match[1]) * factor <= 900:
            return float(match[1]) * factor
    return None


def _points(part: dict[str, Any]) -> list[tuple[float, float]]:
    return [(point["lon"], point["lat"]) for point in part.get("geometry", []) if point]


def _way(element: dict[str, Any]) -> BaseGeometry | None:
    points = _points(element)
    if len(points) < 4 or points[0] != points[-1]:
        return None
    return clean(Polygon(points))


def _relation(element: dict[str, Any]) -> BaseGeometry | None:
    rings: dict[str, list[Any]] = {"outer": [], "inner": []}
    for member in element.get("members", []):
        points = _points(member)
        if len(points) > 1 and member.get("role") in rings:
            rings[member["role"]].append(shapely.LineString(points))
    # An outline can be split over several ways, so they are joined first.
    outer = unary_union(list(polygonize(unary_union(rings["outer"])))) if rings["outer"] else None
    if outer is None:
        return None
    if rings["inner"]:
        outer = outer.difference(unary_union(list(polygonize(unary_union(rings["inner"])))))
    return clean(outer)


def clean(shape: BaseGeometry) -> BaseGeometry | None:
    """Repair a self-crossing outline and keep only its surfaces."""
    fixed = shape if shape.is_valid else shapely.make_valid(shape)
    if isinstance(fixed, Polygon | MultiPolygon):
        return fixed
    surfaces = [part for part in getattr(fixed, "geoms", []) if isinstance(part, Polygon)]
    return MultiPolygon(surfaces) if surfaces else None
