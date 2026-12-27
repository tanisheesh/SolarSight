"""Energy that a roof loses because taller buildings stand around it."""

import math

import numpy as np
import numpy.typing as npt
import shapely

from solarsight.solar import AZIMUTH_BINS, ELEVATION_BINS, SolarYear

Array = npt.NDArray[np.float64]
Shapes = npt.NDArray[np.object_]

REACH_M = 150.0
MIN_STEP_M = 0.5  # smaller height differences are within the error of the height data
LARGE_ROOF_M2 = 150.0


def shading_losses(
    roofs: Shapes, roof_heights: Array, obstacles: Shapes, obstacle_heights: Array, year: SolarYear
) -> Array:
    """Share of the yearly energy that is lost, per roof. Unknown heights count as no obstacle."""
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
    horizon = np.zeros((len(points), AZIMUTH_BINS))
    known = np.isfinite(obstacle_heights)
    obstacles, obstacle_heights = obstacles[known], obstacle_heights[known]
    if not len(points) or not len(obstacles):
        return horizon

    bearing = np.radians((np.arange(AZIMUTH_BINS) + 0.5) * 360 / AZIMUTH_BINS)
    x, y = shapely.get_x(points), shapely.get_y(points)
    start = np.stack([np.repeat(x, AZIMUTH_BINS), np.repeat(y, AZIMUTH_BINS)], axis=1)
    step = np.stack([np.sin(bearing), np.cos(bearing)], axis=1) * REACH_M
    rays = shapely.linestrings(np.stack([start, start + np.tile(step, (len(points), 1))], axis=1))

    ray, obstacle = shapely.STRtree(obstacles).query(rays, predicate="intersects")
    point = ray // AZIMUTH_BINS
    rise = obstacle_heights[obstacle] - heights[point]
    taller = rise > MIN_STEP_M  # false for an unknown roof height, and for the roof itself
    ray, obstacle, point, rise = ray[taller], obstacle[taller], point[taller], rise[taller]
    hit = shapely.intersection(rays[ray], obstacles[obstacle])
    distance = np.maximum(shapely.distance(points[point], hit), 1.0)
    np.maximum.at(horizon, (point, ray % AZIMUTH_BINS), np.degrees(np.arctan2(rise, distance)))
    return horizon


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
