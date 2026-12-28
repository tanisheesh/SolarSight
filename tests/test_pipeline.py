import csv
import io
import json
from pathlib import Path
from xml.etree import ElementTree as ET

import openpyxl
import pytest
from conftest import TODAY, TOWN, FakeSources

from solarsight.cli import build_parser, main, parse_bbox
from solarsight.errors import InvalidInputError, NoBuildingsError, SourceError
from solarsight.exports.files import FORMATS, write_all
from solarsight.exports.tables import to_csv, to_kml
from solarsight.land import analyse_land
from solarsight.models import Analysis, BBox, MoneyAssumptions
from solarsight.pipeline import analyse
from solarsight.settings import Settings
from solarsight.study import compare_ranking


def test_roofs_are_ranked_by_energy(town: Analysis) -> None:
    rows = [feature["properties"] for feature in town.buildings["features"]]
    assert [row["id"] for row in rows] == ["way/1", "way/2", "CODE+2"]
    assert [row["rank"] for row in rows] == [1, 2, 3]
    assert rows[0]["annual_kwh"] > rows[1]["annual_kwh"] > rows[2]["annual_kwh"]


def test_each_roof_has_its_own_shade(town: Analysis) -> None:
    """The first version gave every roof the same sunlight."""
    school, tower, _ = (feature["properties"] for feature in town.buildings["features"])
    assert school["shading_loss"] > 0.01
    assert tower["shading_loss"] == 0
    assert school["yield_kwh_per_kw"] < tower["yield_kwh_per_kw"]


def test_the_shade_names_its_cause(town: Analysis) -> None:
    school, tower, _ = (feature["properties"] for feature in town.buildings["features"])
    assert [cause["id"] for cause in school["shaded_by"]] == ["way/2"]
    assert school["shaded_by"][0]["share"] == pytest.approx(school["shading_loss"], abs=2e-3)
    assert len(school["shading_by_month"]) == 12
    assert len(school["horizon"]) == 36
    assert max(school["horizon"][17:19]) > max(school["horizon"][0], 0)
    assert (tower["shaded_by"], tower["horizon"], tower["shading_by_month"]) == ([], [], [])


def test_the_year_can_be_chosen(settings: Settings) -> None:
    result = analyse(TOWN, FakeSources(), settings, today=TODAY, year=2021)
    assert result.solar.weather_year == 2021
    assert result.seasons is not None
    assert result.seasons.year == 2021
    for year in (2018, 2026):
        with pytest.raises(InvalidInputError, match="between 2019 and 2025"):
            analyse(TOWN, FakeSources(), settings, today=TODAY, year=year)


def test_open_land(settings: Settings) -> None:
    result = analyse_land(TOWN, FakeSources(), settings, today=TODAY)
    assert [cover.name for cover in result.cover] == ["Bare ground", "Water"]
    assert result.solar.yield_kwh_per_kw > 1000
    assert result.warnings == []
    broken = analyse_land(TOWN, FakeSources(("land_cover", "seasons")), settings, today=TODAY)
    assert (broken.cover, broken.seasons, len(broken.warnings)) == ([], None, 2)
    offline = FakeSources()
    offline.has_satellite = False
    assert "not set up" in analyse_land(TOWN, offline, settings, today=TODAY).warnings[0]
    with pytest.raises(InvalidInputError, match="At most 100 km2"):
        analyse_land(BBox(west=80, south=12, east=80.2, north=12.2), offline, settings)


def test_shade_is_unknown_without_a_height(settings: Settings) -> None:
    result = analyse(TOWN, FakeSources(("heights",)), settings, today=TODAY)
    rows = {row["properties"]["id"]: row["properties"] for row in result.buildings["features"]}
    assert rows["CODE+2"]["height_m"] is None
    assert rows["CODE+2"]["shading_loss"] is None
    assert rows["way/1"]["shading_loss"] > 0.01
    assert result.totals.without_height == 1


def test_totals_are_the_sum_of_the_roofs(town: Analysis) -> None:
    rows = [feature["properties"] for feature in town.buildings["features"]]
    assert town.totals.annual_kwh == pytest.approx(sum(r["annual_kwh"] for r in rows), abs=3)
    assert town.totals.panels == sum(r["panels"] for r in rows)
    assert town.totals.buildings == 3


def test_clouds_do_not_change_the_energy(town: Analysis, settings: Settings) -> None:
    """The sunlight was measured under the clouds. Taking them off again would count them twice."""
    without = analyse(TOWN, FakeSources(("sky",)), settings, today=TODAY)
    assert without.totals.annual_kwh == town.totals.annual_kwh
    assert without.sky is None


@pytest.mark.parametrize("broken", ["detected", "heights", "sky", "seasons"])
def test_a_missing_satellite_source_becomes_a_note(broken: str, settings: Settings) -> None:
    result = analyse(TOWN, FakeSources((broken,)), settings, today=TODAY)
    assert result.totals.buildings >= 2
    assert len(result.warnings) == 1


def test_no_sunlight_or_no_map_stops_the_analysis(settings: Settings) -> None:
    with pytest.raises(SourceError, match="weather"):
        analyse(TOWN, FakeSources(("weather",)), settings, today=TODAY)
    with pytest.raises(SourceError, match="Building maps"):
        analyse(TOWN, FakeSources(("mapped", "detected")), settings, today=TODAY)


def test_empty_and_large_areas(settings: Settings) -> None:
    empty = FakeSources()
    empty.on_map, empty.seen = [], []
    with pytest.raises(NoBuildingsError):
        analyse(TOWN, empty, settings, today=TODAY)
    with pytest.raises(InvalidInputError, match="At most 1 km2"):
        analyse(BBox(west=80, south=12, east=80.1, north=12.1), empty, settings)


def test_works_without_earth_engine(settings: Settings) -> None:
    sources = FakeSources()
    sources.has_satellite = False
    result = analyse(TOWN, sources, settings, today=TODAY)
    assert result.footprint_sources == {"OpenStreetMap": 2}
    assert "not set up" in result.warnings[0]


def test_every_export_can_be_opened(town: Analysis, tmp_path: Path) -> None:
    paths = write_all(town, MoneyAssumptions(), tmp_path, title="Town")
    assert len(paths) == len(FORMATS)
    assert (tmp_path / "map.png").read_bytes().startswith(b"\x89PNG")
    assert (tmp_path / "report.pdf").read_bytes().startswith(b"%PDF")
    assert len(json.loads((tmp_path / "roofs.geojson").read_text("utf-8"))["features"]) == 3
    saved = Analysis.model_validate_json((tmp_path / "analysis.json").read_text("utf-8"))
    assert saved.model_dump_json() == town.model_dump_json()
    book = openpyxl.load_workbook(tmp_path / "roofs.xlsx")
    assert book.sheetnames == ["Roofs", "Summary", "Assumptions"]
    assert book["Roofs"].max_row == 4


def test_reports_work_without_heights_and_clouds(town: Analysis, tmp_path: Path) -> None:
    assert town.sky is not None
    sky = town.sky.model_copy(update={"cloud_frequency": None})
    changed = town.model_copy(update={"sky": sky}, deep=True)
    for feature in changed.buildings["features"]:
        feature["properties"]["shading_loss"] = None
    write_all(changed, MoneyAssumptions(), tmp_path, title="Town")
    book = openpyxl.load_workbook(tmp_path / "roofs.xlsx")
    assert not any("Cloudy" in str(row[0].value) for row in book["Summary"].rows)


def test_ranking_is_also_given_for_roofs_with_a_height(settings: Settings) -> None:
    analysis = analyse(TOWN, FakeSources(("heights",)), settings, today=TODAY)
    ranking = compare_ranking(analysis)
    assert ranking["roofs"] == 3
    assert ranking["with_height"]["roofs"] == 2


@pytest.mark.parametrize("with_height", [0, 1])
def test_ranking_with_hardly_any_height_can_be_saved(town: Analysis, with_height: int) -> None:
    changed = town.model_copy(deep=True)
    for feature in changed.buildings["features"][with_height:]:
        feature["properties"]["shading_loss"] = None
    ranking = compare_ranking(changed)
    assert ranking["with_height"]["roofs"] == with_height
    assert ranking["with_height"].get("score_0.7_vs_energy") is None
    json.dumps(ranking, allow_nan=False)


def test_names_cannot_run_as_formulas(town: Analysis) -> None:
    names = [row["Name"] for row in csv.DictReader(io.StringIO(to_csv(town)))]
    assert names == ["School", "'=Tower", ""]


def test_kml_is_valid(town: Analysis) -> None:
    marks = ET.fromstring(to_kml(town)).findall(".//{http://www.opengis.net/kml/2.2}Placemark")
    assert len(marks) == 3


def test_cli_input(capsys: pytest.CaptureFixture[str]) -> None:
    assert parse_bbox("80.04,12.82,80.05,12.826").north == 12.826
    with pytest.raises(SystemExit):
        build_parser().parse_args(["run", "--bbox", "1,2,3", "--out", "x"])
    assert main(["run", "--bbox", "80,12,81,13", "--out", "x"]) == 1
    assert "km2" in capsys.readouterr().err


def test_saved_demo_matches_the_study() -> None:
    root = Path(__file__).parents[1]
    saved = (root / "results/kattankulathur/analysis.json").read_text("utf-8")
    assert (root / "web/public/demo/kattankulathur.json").read_text("utf-8") == saved
    study = (root / "results/study.json").read_text("utf-8")
    assert (root / "web/src/data/study.json").read_text("utf-8") == study
    Analysis.model_validate_json(saved)
