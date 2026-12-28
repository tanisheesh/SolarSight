"""Geometry, sunlight, shade, money and score."""

import geopandas as gpd
import numpy as np
import pytest
import shapely
from conftest import TOWN, make_weather, square
from pydantic import ValidationError

from solarsight.buildings import find_shift, merge_footprints, to_table
from solarsight.models import BBox, MoneyAssumptions, PanelAssumptions
from solarsight.money import money
from solarsight.raster import Grid, Raster
from solarsight.scoring import paper_scores, rank_correlation
from solarsight.shading import Shade, horizon_angles, shade_roofs
from solarsight.solar import AZIMUTH_BINS, SolarYear, default_tilt, row_density, solar_year
from solarsight.sources.osm import Footprint


def test_bbox_rejects_swapped_corners() -> None:
    with pytest.raises(ValidationError):
        BBox(west=80.05, south=12.82, east=80.04, north=12.83)


@pytest.mark.parametrize(
    ("longitude", "latitude", "epsg"),
    [(80.04, 12.8, 32644), (77.5, 12.9, 32643), (13.4, 52.5, 32633), (36.8, -1.3, 32737)],
)
def test_metric_projection(longitude: float, latitude: float, epsg: int) -> None:
    box = BBox(west=longitude, south=latitude, east=longitude + 0.01, north=latitude + 0.01)
    assert box.utm_epsg == epsg


def test_area_of_the_box_matches_the_projection() -> None:
    outline = gpd.GeoSeries([shapely.box(*TOWN.as_tuple())], crs=4326).to_crs(TOWN.utm_epsg)
    assert TOWN.area_km2 * 1e6 == pytest.approx(outline.area.iloc[0], rel=0.01)


def test_a_building_in_both_sources_counts_once() -> None:
    mapped = [Footprint("way/1", "OpenStreetMap", square(0, 0, 20))]
    seen = [
        Footprint("A", "Google Open Buildings", square(1, 1, 20)),
        Footprint("B", "Google Open Buildings", square(60, 0, 20)),
        Footprint("tiny", "Google Open Buildings", square(120, 0, 3)),
    ]
    table = merge_footprints(mapped, seen, TOWN.utm_epsg)
    assert table.source_id.tolist() == ["way/1", "B"]
    # Web Mercator would say 421 m2 here.
    assert table.roof_area_m2.iloc[0] == pytest.approx(400, rel=0.01)


def test_maps_that_lie_apart_are_moved_together() -> None:
    """Without the shift, each small house would be counted twice."""
    spots = [(20 * column, 23 * row) for column in range(5) for row in range(5)]
    mapped = [Footprint(f"way/{x}/{y}", "OpenStreetMap", square(x, y, 9)) for x, y in spots]
    seen = [Footprint(f"{x}/{y}", "Google", square(x + 6, y - 3, 9)) for x, y in spots]
    tables = [to_table(part, TOWN.utm_epsg) for part in (mapped, seen)]
    assert find_shift(*tables) == pytest.approx((6, -3), abs=1)
    assert find_shift(tables[0], tables[0]) == (0, 0)
    table = merge_footprints(mapped, seen, TOWN.utm_epsg)
    assert len(table) == 25
    assert set(table.source) == {"OpenStreetMap"}


def test_no_buildings_at_all() -> None:
    assert merge_footprints([], [], 32644).empty


def test_raster_medians() -> None:
    grid = Grid.covering((0, 0, 30, 20), 32644, 10)
    raster = Raster(grid, np.array([[1.0, 2.0, 3.0], [4.0, np.nan, 6.0]]))
    shapes = np.array(
        [
            shapely.box(0, 0, 10, 20),  # two pixels: 1 and 4
            shapely.box(21, 11, 22, 12),  # smaller than a pixel: the nearest one, 3
            shapely.box(500, 500, 510, 510),  # far away
        ]
    )
    np.testing.assert_array_equal(raster.medians(shapes), [2.5, 3.0, np.nan])


def test_energy_parts_add_up(sun: SolarYear) -> None:
    parts = sun.beam_kwh.sum() + sun.sky_kwh + sun.ground_kwh
    assert parts == pytest.approx(sun.annual_kwh, rel=1e-6)
    assert len(sun.monthly_kwh) == 12


def test_yield_is_physically_possible(sun: SolarYear) -> None:
    """One kilowatt can never give more than the sunlight on it times its losses."""
    limit = sun.plane_kwh_m2 * (1 - 0.113) * 0.96
    assert 0.8 * limit < sun.annual_kwh < limit


def test_panels_face_the_equator() -> None:
    for latitude, azimuth in ((30.0, 180.0), (-30.0, 0.0)):
        weather = make_weather(latitude, 20)
        tilted = solar_year(weather, latitude, 20, PanelAssumptions(tilt_degrees=25))
        flat = solar_year(weather, latitude, 20, PanelAssumptions(tilt_degrees=0))
        assert tilted.azimuth == azimuth
        assert tilted.plane_kwh_m2 > flat.plane_kwh_m2


def test_tilt_and_row_distance() -> None:
    assert [default_tilt(value) for value in (2, 13, -15, 52)] == [10, 13, 15, 20]
    assert row_density(12.8, 13) > row_density(28, 20) > row_density(52, 20) >= 0.3


ROOF = np.array([shapely.box(0, 0, 10, 10)])


def shade(sun: SolarYear, walls: list[shapely.Polygon], heights: list[float]) -> Shade:
    return shade_roofs(ROOF, np.array([5.0]), np.array(walls), np.array(heights), sun)


def loss(sun: SolarYear, wall: shapely.Polygon, height: float = 20) -> float:
    return float(shade(sun, [wall], [height]).loss[0])


def test_a_tower_in_the_south_shades_more_than_one_in_the_north() -> None:
    # Far from the equator, because near it the summer sun stands in the north.
    sun = solar_year(make_weather(45, 10), 45, 10, PanelAssumptions())
    south, north = shapely.box(-10, -20, 20, -10), shapely.box(-10, 20, 20, 30)
    assert loss(sun, south) > 1.5 * loss(sun, north) > 0


def test_shade_grows_with_height_and_shrinks_with_distance(sun: SolarYear) -> None:
    near, far = shapely.box(-10, -20, 20, -10), shapely.box(-10, -80, 20, -70)
    assert loss(sun, near, 30) > loss(sun, near, 10) > 0
    assert loss(sun, near) > loss(sun, far)
    assert loss(sun, near, 300) < 1


def test_no_shade_from_lower_unknown_or_own_roof(sun: SolarYear) -> None:
    beside = shapely.box(-10, -20, 20, -10)
    assert loss(sun, beside, 4) == 0
    assert loss(sun, beside, float("nan")) == 0
    assert loss(sun, ROOF[0], 5) == 0


def test_horizon_angle_and_direction() -> None:
    wall = np.array([shapely.box(10, -50, 11, 50)])
    point = np.array([shapely.Point(0, 0)])
    angles, blocker = horizon_angles(point, np.array([0.0]), wall, np.array([10.0]))
    horizon = angles[0]
    east = AZIMUTH_BINS // 4
    assert horizon[east] == pytest.approx(45, abs=0.2)
    assert horizon[east + AZIMUTH_BINS // 2] == 0
    assert (blocker[0, east], blocker[0, east + AZIMUTH_BINS // 2]) == (0, -1)


def test_the_loss_is_split_between_its_causes(sun: SolarYear) -> None:
    unknown, south = shapely.box(-10, 20, 20, 30), shapely.box(-10, -20, 20, -10)
    west, behind = shapely.box(-20, -5, -10, 15), shapely.box(-10, -40, 20, -30)
    result = shade(sun, [unknown, south, west, behind], [float("nan"), 30, 20, 20])
    causes = dict(result.causes[0])
    # The low building behind the high one takes nothing more, and the unknown one is not known.
    assert set(causes) == {1, 2}
    assert sum(causes.values()) == pytest.approx(result.loss[0], abs=2e-3)


def test_the_months_add_up_to_the_year(sun: SolarYear) -> None:
    result = shade(sun, [shapely.box(-10, -20, 20, -10)], [20])
    lost = (result.loss_by_month[0] * sun.monthly_kwh).sum()
    assert lost / sun.annual_kwh == pytest.approx(result.loss[0], rel=1e-6)
    # The winter sun is low, so a wall in the south takes more of it.
    assert result.loss_by_month[0][11] > result.loss_by_month[0][5]


def test_the_climate_of_a_typical_year(sun: SolarYear) -> None:
    climate = sun.climate
    assert sum(climate.monthly_ghi_kwh_m2) == pytest.approx(sun.ghi_kwh_m2, abs=1)
    assert sum(climate.monthly_plane_kwh_m2) == pytest.approx(sun.plane_kwh_m2, abs=1)
    assert climate.years[-1] == 2025
    assert climate.yearly_ghi_kwh_m2[0] < climate.yearly_ghi_kwh_m2[-1]


def test_payback_follows_the_numbers() -> None:
    plain = MoneyAssumptions(
        cost_per_kw=50_000, tariff_per_kwh=10, maintenance_fraction=0, degradation_per_year=0
    )
    assert money(1, 1000, plain).payback_years == pytest.approx(5)
    assert money(1, 2000, plain).payback_years == pytest.approx(2.5)
    assert money(1, 1000, plain).lifetime_net == pytest.approx(200_000)
    assert money(1, 100, plain).payback_years is None


def test_published_score() -> None:
    scores = paper_scores(np.array([200.0, 100.0]), np.array([0.2, 0.0]))
    np.testing.assert_allclose(scores, [0.94, 0.65])


def test_rank_correlation() -> None:
    values = np.array([1.0, 2.0, 2.0, 5.0])
    assert rank_correlation(values, values**3) == pytest.approx(1)
    assert rank_correlation(values, -values) == pytest.approx(-1)
    assert np.isnan(rank_correlation(values, np.ones(4)))
