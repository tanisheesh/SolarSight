"""One table of buildings from two footprint sources."""

import geopandas as gpd
import numpy as np
import shapely

from solarsight.sources.osm import Footprint

MIN_ROOF_M2 = 15.0
# An Open Buildings outline that shares more than this with OpenStreetMap is the same building.
MAX_OVERLAP = 0.1


def to_table(footprints: list[Footprint], epsg: int) -> gpd.GeoDataFrame:
    """Project to metres, so that areas and distances are true."""
    table = gpd.GeoDataFrame(
        {
            "source_id": [item.source_id for item in footprints],
            "source": [item.source for item in footprints],
            "name": [item.name for item in footprints],
            "height_m": np.array([item.height_m for item in footprints], dtype=float),
        },
        geometry=[item.outline for item in footprints],
        crs=4326,
    ).to_crs(epsg)
    table["roof_area_m2"] = table.area
    return table


def merge_footprints(
    mapped: list[Footprint], detected: list[Footprint], epsg: int
) -> gpd.GeoDataFrame:
    """Keep every mapped building and add the detected ones that the map does not have."""
    first, second = to_table(mapped, epsg), to_table(detected, epsg)
    if len(first) and len(second):
        second = second[overlap_share(second, first) <= MAX_OVERLAP]
    parts = [part for part in (first, second) if len(part)]
    if not parts:
        return first
    table = gpd.GeoDataFrame(gpd.pd.concat(parts, ignore_index=True), crs=epsg)
    return table[table.roof_area_m2 >= MIN_ROOF_M2].reset_index(drop=True)


def overlap_share(table: gpd.GeoDataFrame, other: gpd.GeoDataFrame) -> np.ndarray:
    """Share of each outline of `table` that lies on any outline of `other`."""
    left, right = table.sindex.query(other.geometry, predicate="intersects")[::-1]
    shapes, others = table.geometry.to_numpy(), other.geometry.to_numpy()
    shared = shapely.area(shapely.intersection(shapes[left], others[right]))
    total = np.zeros(len(table))
    np.add.at(total, left, shared)
    return total / table.area.to_numpy()


def inside(table: gpd.GeoDataFrame, area: shapely.Polygon) -> np.ndarray:
    """A building belongs to the area that holds its middle, so neighbours never share one."""
    return np.asarray(shapely.intersects(area, shapely.centroid(table.geometry.to_numpy())))
