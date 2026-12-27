"""CSV, GeoJSON and KML. They need nothing beyond the standard library."""

import csv
import io
import json
from typing import Any
from xml.etree import ElementTree as ET

from solarsight.models import Analysis

HEADINGS: dict[str, str] = {
    "rank": "Rank",
    "id": "Building ID",
    "name": "Name",
    "source": "Footprint source",
    "roof_area_m2": "Roof area (m2)",
    "usable_area_m2": "Usable area (m2)",
    "panels": "Panels",
    "capacity_kw": "Capacity (kW)",
    "annual_kwh": "Energy (kWh/year)",
    "yield_kwh_per_kw": "Yield (kWh/kW/year)",
    "shading_loss": "Shading loss (share)",
    "height_m": "Height (m)",
    "cloud_frequency": "Cloudy views (share)",
    "ndvi_nearby": "NDVI within 10 m",
    "paper_score": "Score of the published method",
}
KML = "http://www.opengis.net/kml/2.2"


def rows(analysis: Analysis) -> list[dict[str, Any]]:
    return [feature["properties"] for feature in analysis.buildings["features"]]


def safe_cell(value: Any) -> Any:
    """Names come from a public map. A leading = or + would run as a formula in a spreadsheet."""
    if isinstance(value, str) and value[:1] in {"=", "+", "-", "@", "\t", "\r"}:
        return "'" + value
    return value


def to_csv(analysis: Analysis) -> str:
    text = io.StringIO()
    writer = csv.writer(text, lineterminator="\n")
    writer.writerow(HEADINGS.values())
    for row in rows(analysis):
        writer.writerow([safe_cell(row[key]) for key in HEADINGS])
    return text.getvalue()


def to_geojson_text(analysis: Analysis) -> str:
    return json.dumps(analysis.buildings, ensure_ascii=False, separators=(",", ":"))


def to_kml(analysis: Analysis) -> str:
    ET.register_namespace("", KML)
    root = ET.Element(f"{{{KML}}}kml")
    document = ET.SubElement(root, f"{{{KML}}}Document")
    ET.SubElement(document, f"{{{KML}}}name").text = "SolarSight"
    for feature in analysis.buildings["features"]:
        row = feature["properties"]
        mark = ET.SubElement(document, f"{{{KML}}}Placemark")
        ET.SubElement(mark, f"{{{KML}}}name").text = row["name"] or f"Roof {row['rank']}"
        ET.SubElement(mark, f"{{{KML}}}description").text = (
            f"{row['annual_kwh']:,.0f} kWh per year from {row['capacity_kw']:,.1f} kW "
            f"on {row['roof_area_m2']:,.0f} m2 of roof"
        )
        shapes = ET.SubElement(mark, f"{{{KML}}}MultiGeometry")
        geometry = feature["geometry"]
        parts = geometry["coordinates"]
        for polygon in [parts] if geometry["type"] == "Polygon" else parts:
            _kml_polygon(shapes, polygon)
    return ET.tostring(root, encoding="unicode", xml_declaration=True)


def _kml_polygon(parent: ET.Element, polygon: Any) -> None:
    shape = ET.SubElement(parent, f"{{{KML}}}Polygon")
    for index, ring in enumerate(polygon):
        kind = "innerBoundaryIs" if index else "outerBoundaryIs"
        line = ET.SubElement(ET.SubElement(shape, f"{{{KML}}}{kind}"), f"{{{KML}}}LinearRing")
        ET.SubElement(line, f"{{{KML}}}coordinates").text = " ".join(
            f"{point[0]},{point[1]}" for point in ring
        )
