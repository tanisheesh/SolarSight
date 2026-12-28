import json
import traceback
from pathlib import Path

import httpx
import pandas as pd
import pytest
from pydantic import SecretStr

from solarsight.errors import SourceError
from solarsight.models import BBox
from solarsight.settings import Settings
from solarsight.sources import earth_engine
from solarsight.sources.earth_engine import monthly_clouds
from solarsight.sources.http import JsonClient
from solarsight.sources.nasa_power import HOURLY, last_full_year, parse_hours, parse_months
from solarsight.sources.osm import fetch_footprints, parse_footprints, parse_height

RING = [(0, 0), (0, 4), (4, 4), (4, 0), (0, 0)]
HOLE = [(1, 1), (1, 2), (2, 2), (2, 1), (1, 1)]


def points(ring: list[tuple[int, int]]) -> list[dict[str, int]]:
    return [{"lon": x, "lat": y} for x, y in ring]


def way(ring: list[tuple[int, int]], **tags: str) -> dict[str, object]:
    return {
        "type": "way",
        "id": 7,
        "tags": {"building": "yes", **tags},
        "geometry": points(ring),
    }


def test_way_becomes_a_footprint() -> None:
    [found] = parse_footprints({"elements": [way(RING, name="Hall", height="12 m")]})
    assert (found.source_id, found.name, found.height_m) == ("way/7", "Hall", 12)
    assert found.outline.area == 16


def test_open_lines_and_roofs_on_poles_are_skipped() -> None:
    assert parse_footprints({"elements": [way(RING[:-1]), way(RING, building="roof")]}) == []


def test_relation_with_a_split_outline_keeps_its_courtyard() -> None:
    relation = {
        "type": "relation",
        "id": 9,
        "tags": {"building": "yes"},
        "members": [
            {"role": "outer", "geometry": points(RING[:3])},
            {"role": "outer", "geometry": points(RING[2:])},
            {"role": "inner", "geometry": points(HOLE)},
        ],
    }
    [found] = parse_footprints({"elements": [relation]})
    assert found.outline.area == 15


@pytest.mark.parametrize(
    ("tags", "height"),
    [
        ({"height": "9.5"}, 9.5),
        ({"building:levels": "3"}, 9),
        ({"height": "tall", "building:levels": "2"}, 6),
        ({"height": "-3"}, None),
        ({}, None),
    ],
)
def test_heights(tags: dict[str, str], height: float | None) -> None:
    assert parse_height(tags) == height


def test_a_map_server_that_stops_halfway_is_replaced() -> None:
    halfway = httpx.Response(200, json={"elements": [], "remark": "runtime error: timed out"})
    whole = httpx.Response(200, json={"elements": [way(RING)]})
    area = BBox(west=0, south=0, east=0.001, north=0.001)
    assert len(fetch_footprints(client(halfway, whole), area)) == 1
    for bad in (halfway, httpx.Response(200, json=[])):
        with pytest.raises(SourceError, match="OpenStreetMap"):
            fetch_footprints(client(bad, bad), area)


def hourly(ghi: dict[str, float]) -> dict[str, object]:
    values = {key: dict.fromkeys(ghi, 20.0) for key in HOURLY}
    return {"properties": {"parameter": {**values, "ALLSKY_SFC_SW_DWN": ghi}}}


def test_hours_are_taken_at_their_middle() -> None:
    frame = parse_hours(hourly({"2025010106": 100, "2025010107": -0.5}))
    assert frame.index[0] == pd.Timestamp("2025-01-01 06:30", tz="UTC")
    assert frame["ghi"].tolist() == [100, 0]


def test_many_missing_hours_are_an_error() -> None:
    with pytest.raises(SourceError, match="too many hours"):
        parse_hours(hourly({"2025010106": -999, "2025010107": 100}))


def test_months_leave_out_the_yearly_mean_and_broken_years() -> None:
    values = {f"{year}{month:02}": 5.0 for year in range(2001, 2013) for month in range(1, 14)}
    values["200506"] = -999
    frame = parse_months({"properties": {"parameter": {"ALLSKY_SFC_SW_DWN": values}}})
    assert list(frame.columns) == list(range(1, 13))
    assert 2005 not in frame.index
    assert len(frame) == 11


def test_a_year_counts_from_april() -> None:
    assert last_full_year(pd.Timestamp("2026-03-31").date()) == 2024
    assert last_full_year(pd.Timestamp("2026-04-01").date()) == 2025


def client(*answers: httpx.Response) -> JsonClient:
    queue = list(answers)
    transport = httpx.MockTransport(lambda _: queue.pop(0))
    return JsonClient("test", 5, transport=transport, pause=0)


def test_client_tries_again_when_a_server_is_busy() -> None:
    busy, good = httpx.Response(503), httpx.Response(200, json={"ok": True})
    assert client(busy, good).get("X", "https://example.org") == {"ok": True}


@pytest.mark.parametrize(
    "answers",
    [
        [httpx.Response(429)] * 3,
        [httpx.Response(404)],
        # PVGIS has answered like this: an HTML page with status 200
        [httpx.Response(200, text="<html>")],
    ],
)
def test_client_reports_bad_answers(answers: list[httpx.Response]) -> None:
    with pytest.raises(SourceError, match=r"^X: "):
        client(*answers).get("X", "https://example.org")


def test_key_can_be_text_or_a_file(tmp_path: Path) -> None:
    text = json.dumps({"type": "service_account", "client_email": "a@b"})
    file = tmp_path / "key.json"
    file.write_text(text, encoding="utf-8")
    for value in (text, str(file)):
        settings = Settings(_env_file=None, gee_project_id="p", gee_service_account_key=value)
        assert settings.service_account()["client_email"] == "a@b"


def test_a_broken_key_is_never_repeated_in_the_error() -> None:
    settings = Settings(_env_file=None, gee_service_account_key='{"private_key": "SECRET')
    with pytest.raises(SourceError) as caught:
        settings.service_account()
    assert "SECRET" not in str(caught.value)
    assert "SECRET" not in repr(settings)


@pytest.mark.parametrize("damaged", ["'{SECRET", "SECRET\0", "SECRET" * 200])
def test_a_damaged_key_does_not_reach_a_log(damaged: str) -> None:
    """Text that does not start like JSON is read as a path, and the error of a path names it."""
    settings = Settings(_env_file=None, gee_service_account_key=damaged)
    with pytest.raises(SourceError) as caught:
        settings.service_account()
    assert "SECRET" not in "".join(traceback.format_exception(caught.value))


def test_views_of_one_day_count_once() -> None:
    day = 86_400_000
    january = 1_735_689_600_000.0  # 2025-01-01
    pairs = [(january, 0.2), (january + 5000, 0.4), (january + day, 1.0), (january + 40 * day, 0.0)]
    views, share = monthly_clouds(pairs)
    assert views[:3] == [2, 1, 0]
    assert share[:3] == [0.65, 0, None]


KEY = SecretStr('{"type": "service_account", "client_email": "a@example.org"}')
ENGINE = "solarsight.sources.earth_engine"


def test_earth_engine_signs_in_once(monkeypatch: pytest.MonkeyPatch) -> None:
    projects: list[str] = []
    monkeypatch.setattr(f"{ENGINE}._connected", set())
    monkeypatch.setattr(f"{ENGINE}.ee.ServiceAccountCredentials", lambda *_, **__: None)
    monkeypatch.setattr(f"{ENGINE}.ee.Initialize", lambda _, project: projects.append(project))
    settings = Settings(_env_file=None, gee_project_id="p", gee_service_account_key=KEY)
    earth_engine.connect(settings)
    earth_engine.connect(settings)
    assert projects == ["p"]


def test_a_failed_sign_in_is_tried_again(monkeypatch: pytest.MonkeyPatch) -> None:
    attempts: list[str] = []

    def refuse(_: object, project: str) -> None:
        attempts.append(project)
        raise OSError(f"no access to {project}")

    monkeypatch.setattr(f"{ENGINE}._connected", set())
    monkeypatch.setattr(f"{ENGINE}.ee.ServiceAccountCredentials", lambda *_, **__: None)
    monkeypatch.setattr(f"{ENGINE}.ee.Initialize", refuse)
    settings = Settings(_env_file=None, gee_project_id="secret-name", gee_service_account_key=KEY)
    for _ in range(2):
        with pytest.raises(SourceError) as failure:
            earth_engine.connect(settings)
        assert "secret-name" not in str(failure.value)
    assert len(attempts) == 2
