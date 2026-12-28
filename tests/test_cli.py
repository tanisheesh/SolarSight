"""The command line, with saved answers instead of the network."""

import json
from pathlib import Path

import pytest
from conftest import FakeSources

from solarsight import cli

AREA = "--bbox=80.0400,12.8200,80.0420,12.8220"


@pytest.fixture(autouse=True)
def no_network(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(cli, "LiveSources", lambda *_: FakeSources())


def test_a_run_uses_the_chosen_year(tmp_path: Path) -> None:
    arguments = ["run", AREA, "--year", "2021", "--formats", "json", "--out", str(tmp_path)]
    assert cli.main(arguments) == 0
    saved = json.loads((tmp_path / "analysis.json").read_text("utf-8"))
    assert saved["solar"]["weather_year"] == 2021


def test_a_year_without_data_is_an_error(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert cli.main(["run", AREA, "--year", "2001", "--out", str(tmp_path)]) == 1
    assert "error:" in capsys.readouterr().err
    assert not list(tmp_path.iterdir())
