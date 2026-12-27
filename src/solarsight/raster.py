"""Small rasters on a metric grid, and their values under a building outline."""

import math
from dataclasses import dataclass

import numpy as np
import numpy.typing as npt
import shapely

Array = npt.NDArray[np.float64]


@dataclass(frozen=True)
class Grid:
    """`left` and `top` are the outer corner of the first pixel, in metres."""

    epsg: int
    left: float
    top: float
    scale: float
    columns: int
    rows: int

    @classmethod
    def covering(cls, bounds: tuple[float, float, float, float], epsg: int, scale: float) -> "Grid":
        west, south, east, north = bounds
        left, top = math.floor(west / scale) * scale, math.ceil(north / scale) * scale
        columns, rows = math.ceil((east - left) / scale), math.ceil((top - south) / scale)
        return cls(epsg, left, top, scale, columns, rows)

    def centers(self) -> npt.NDArray[np.object_]:
        x = self.left + (np.arange(self.columns) + 0.5) * self.scale
        y = self.top - (np.arange(self.rows) + 0.5) * self.scale
        grid_x, grid_y = np.meshgrid(x, y)
        return np.asarray(shapely.points(grid_x.ravel(), grid_y.ravel()))


@dataclass(frozen=True)
class Raster:
    grid: Grid
    values: Array

    def medians(self, outlines: npt.NDArray[np.object_]) -> Array:
        """Median inside each outline, or the nearest pixel for one smaller than a pixel."""
        flat = self.values.ravel()
        known = np.isfinite(flat)
        result = np.full(len(outlines), np.nan)
        if not known.any() or not len(outlines):
            return result
        flat, centers = flat[known], self.grid.centers()[known]
        tree = shapely.STRtree(centers)
        shape_index, pixel_index = tree.query(outlines, predicate="intersects")
        order = np.argsort(shape_index, kind="stable")
        shape_index, pixel_index = shape_index[order], pixel_index[order]
        found, starts = np.unique(shape_index, return_index=True)
        for shape, pixels in zip(found, np.split(pixel_index, starts[1:]), strict=True):
            result[shape] = np.median(flat[pixels])
        empty = np.flatnonzero(np.isnan(result))
        if len(empty):
            near_shape, near_pixel = tree.query_nearest(
                shapely.centroid(outlines[empty]),
                max_distance=self.grid.scale * 2,
                all_matches=False,
            )
            result[empty[near_shape]] = flat[near_pixel]
        return result
