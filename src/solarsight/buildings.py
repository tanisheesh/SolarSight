"""One table of buildings from two footprint sources."""

import geopandas as gpd
import numpy as np
import numpy.typing as npt
import pandas as pd
import shapely

from solarsight.sources.osm import Footprint

Shapes = npt.NDArray[np.object_]
Indices = npt.NDArray[np.int64]
Shares = npt.NDArray[np.float64]

MIN_ROOF_M2 = 15.0
# An Open Buildings outline that shares more than this with OpenStreetMap is the same building.
MAX_OVERLAP = 0.1
# Two outlines are the same building when they share this much of their joint area.
SAME_BUILDING = 0.5
MAX_SHIFT_M = 8
MIN_FIT = 8.0  # sum of the shared parts, so about ten good matches
SHIFT_SAMPLE = 400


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
        # The map stays in place, so that the roofs fit the map that people see.
        east, north = find_shift(first, second)
        second = second.set_geometry(second.translate(-east, -north))
        second = second[overlap_share(second, first) <= MAX_OVERLAP]
    parts = [part for part in (first, second) if len(part)]
    if not parts:
        return first
    table = gpd.GeoDataFrame(pd.concat(parts, ignore_index=True), crs=epsg)
    return table[table.roof_area_m2 >= MIN_ROOF_M2].reset_index(drop=True)


def same_buildings(first: Shapes, second: Shapes) -> tuple[Indices, Indices, Shares]:
    """Index pairs of the outlines that show the same building, and how much they share."""
    left, right = shapely.STRtree(second).query(first, predicate="intersects")
    shared = shapely.area(shapely.intersection(first[left], second[right]))
    joint = shapely.area(first)[left] + shapely.area(second)[right] - shared
    share = shared / joint
    same = share >= SAME_BUILDING
    return left[same], right[same], share[same]


def find_shift(mapped: gpd.GeoDataFrame, detected: gpd.GeoDataFrame) -> tuple[int, int]:
    """Metres (east, north) that move the map onto the detected outlines.

    The two were drawn on different aerial images, which can lie several metres apart. The best
    shift gives the most and the closest matches. It has to be clearly better than no shift.
    """
    outlines, others = mapped.geometry.to_numpy(), detected.geometry.to_numpy()
    outlines = outlines[:: max(len(outlines) // SHIFT_SAMPLE, 1)]

    def fit(shift: tuple[int, int]) -> float:
        moved = shapely.transform(outlines, lambda points: points + np.array(shift))
        return float(same_buildings(moved, others)[2].sum())

    steps = range(-MAX_SHIFT_M, MAX_SHIFT_M + 1, 2)
    rough = max(((x, y) for x in steps for y in steps), key=fit)
    near = [(rough[0] + x, rough[1] + y) for x in (-1, 0, 1) for y in (-1, 0, 1)]
    best = max(near, key=fit)
    return best if fit(best) >= max(MIN_FIT, 1.2 * fit((0, 0))) else (0, 0)


def overlap_share(table: gpd.GeoDataFrame, other: gpd.GeoDataFrame) -> np.ndarray:
    """Share of each outline of `table` that lies on any outline of `other`."""
    left, right = table.sindex.query(other.geometry, predicate="intersects")[::-1]
    shapes, others = table.geometry.to_numpy(), other.geometry.to_numpy()
    shared = shapely.area(shapely.intersection(shapes[left], others[right]))
    total = np.zeros(len(table))
    np.add.at(total, left, shared)
    return np.asarray(total / table.area.to_numpy())


def inside(table: gpd.GeoDataFrame, area: shapely.Polygon) -> np.ndarray:
    """A building belongs to the area that holds its middle, so neighbours never share one."""
    return np.asarray(shapely.intersects(area, shapely.centroid(table.geometry.to_numpy())))
