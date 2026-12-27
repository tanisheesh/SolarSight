"""Energy that a roof loses because taller buildings stand around it."""

import math

import numpy as np
import numpy.typing as npt
import shapely

from solarsight.solar import AZIMUTH_BINS, ELEVATION_BINS, SolarYear

Array = npt.NDArray[np.float64]
Shapes = npt.NDArray[np.object_]
Indices = npt.NDArray[np.int64]

REACH_M = 150.0
MIN_STEP_M = 0.5  # smaller height differences are within the error of the height data
LARGE_ROOF_M2 = 150.0
LOWEST_SLOPE = math.tan(math.radians(1))  # one degree of sky
PAIRS_AT_ONCE = 4000


def shading_losses(
    roofs: Shapes, roof_heights: Array, obstacles: Shapes, obstacle_heights: Array, year: SolarYear
) -> Array:
    """Share of the yearly energy that is lost, per roof.

    All shapes are in metres, in the same projection. An unknown height counts as no obstacle, and
    a roof without a height loses nothing here. The caller marks such a roof as unknown.
    """
    points, owner = roof_points(roofs)
    horizon = horizon_angles(points, roof_heights[owner], obstacles, obstacle_heights)
    lost = lost_energy(horizon, year) / year.annual_kwh
    return np.bincount(owner, weights=lost, minlength=len(roofs)) / np.bincount(
        owner, minlength=len(roofs)
    )


def roof_points(roofs: Shapes) -> tuple[Shapes, npt.NDArray[np.int64]]:
    """One point on a small roof, five on a large one, and the roof of each point."""
    points: list[shapely.Point] = []
    owner: list[int] = []
    for index, roof in enumerate(roofs):
        middle = roof.representative_point()
        found = [middle]
        if roof.area > LARGE_ROOF_M2:
            west, south, east, north = roof.bounds
            corners = [(west, south), (west, north), (east, south), (east, north)]
            halfway = [shapely.Point((middle.x + x) / 2, (middle.y + y) / 2) for x, y in corners]
            found += [point for point in halfway if roof.contains(point)]
        points += found
        owner += [index] * len(found)
    return np.array(points, dtype=object), np.array(owner, dtype=np.int64)


def horizon_angles(
    points: Shapes, heights: Array, obstacles: Shapes, obstacle_heights: Array
) -> Array:
    """Highest obstacle in degrees above the roof, for each point and compass direction."""
    steepest = np.zeros(len(points) * AZIMUTH_BINS)
    known = np.isfinite(obstacle_heights)
    obstacles, obstacle_heights = obstacles[known], obstacle_heights[known]
    if not len(points) or not len(obstacles):
        return steepest.reshape(-1, AZIMUTH_BINS)

    tree = shapely.STRtree(obstacles)
    point, obstacle = tree.query(points, predicate="dwithin", distance=REACH_M)
    rise = obstacle_heights[obstacle] - heights[point]
    # False for an unknown roof height, for the roof itself and for what is too low to matter.
    distance = shapely.distance(points[point], obstacles[obstacle])
    taller = (rise > MIN_STEP_M) & (rise > distance * LOWEST_SLOPE)
    point, obstacle, rise = point[taller], obstacle[taller], rise[taller]

    starts, ends, first, count = _walls(obstacles)
    origin = shapely.get_coordinates(points)
    for part in np.array_split(np.arange(len(point)), len(point) // PAIRS_AT_ONCE + 1):
        pair = np.repeat(part, count[obstacle[part]])
        offset = np.arange(len(pair)) - np.repeat(
            np.cumsum(count[obstacle[part]]) - count[obstacle[part]], count[obstacle[part]]
        )
        wall = first[obstacle[pair]] + offset
        here = origin[point[pair]]
        hit, bearing, away = _rays_to_walls(starts[wall] - here, ends[wall] - here)
        slope = rise[pair[hit]] / np.maximum(away, 1.0)
        np.maximum.at(steepest, point[pair[hit]] * AZIMUTH_BINS + bearing, slope)
    return np.degrees(np.arctan(steepest)).reshape(-1, AZIMUTH_BINS)


def _walls(shapes: Shapes) -> tuple[Array, Array, Indices, Indices]:
    """Start and end of every outer wall, and which of them belong to each shape."""
    parts, owner = shapely.get_parts(shapes, return_index=True)
    corners, ring = shapely.get_coordinates(shapely.get_exterior_ring(parts), return_index=True)
    joined = ring[1:] == ring[:-1]
    count = np.bincount(owner[ring[:-1][joined]], minlength=len(shapes))
    return corners[:-1][joined], corners[1:][joined], np.cumsum(count) - count, count


def _rays_to_walls(start: Array, end: Array) -> tuple[Indices, Indices, Array]:
    """Which wall meets which compass direction, and how far away. The point is the origin."""
    angle = np.radians((np.arange(AZIMUTH_BINS) + 0.5) * 360 / AZIMUTH_BINS)
    east, north = np.sin(angle), np.cos(angle)
    along = end - start
    side = start[:, :1] * north - start[:, 1:] * east
    turn = east * along[:, 1:] - north * along[:, :1]
    with np.errstate(divide="ignore", invalid="ignore"):
        position = side / turn
        away = (start[:, 0] * along[:, 1] - start[:, 1] * along[:, 0])[:, None] / turn
        meets = (position >= 0) & (position <= 1) & (away > 0) & (away <= REACH_M)
    wall, bearing = np.nonzero(meets)
    return wall, bearing, away[wall, bearing]


def lost_energy(horizon: Array, year: SolarYear) -> Array:
    """Direct light from below the horizon line, and the part of the sky behind it."""
    below = np.concatenate([np.zeros((AZIMUTH_BINS, 1)), year.beam_kwh.cumsum(axis=1)], axis=1)
    angle = np.clip(horizon, 0, ELEVATION_BINS)
    low = np.minimum(angle.astype(int), ELEVATION_BINS - 1)
    direction = np.arange(AZIMUTH_BINS)
    direct = below[direction, low] + (angle - low) * (
        below[direction, low + 1] - below[direction, low]
    )
    hidden_sky = np.sin(angle * math.pi / 180) ** 2
    return np.asarray(direct.sum(axis=1) + hidden_sky.mean(axis=1) * year.sky_kwh)
