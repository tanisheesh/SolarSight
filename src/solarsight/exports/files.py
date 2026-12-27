"""Save an analysis in every format at once."""

from collections.abc import Callable, Iterable
from pathlib import Path

from solarsight.exports.tables import to_csv, to_geojson_text, to_kml
from solarsight.models import Analysis, MoneyAssumptions

TEXT_WRITERS: dict[str, tuple[str, Callable[[Analysis], str]]] = {
    "csv": ("roofs.csv", to_csv),
    "geojson": ("roofs.geojson", to_geojson_text),
    "kml": ("roofs.kml", to_kml),
    "json": ("analysis.json", lambda analysis: analysis.model_dump_json()),
}
FORMATS = (*TEXT_WRITERS, "xlsx", "png", "pdf")


def write_all(
    analysis: Analysis,
    money: MoneyAssumptions,
    folder: Path,
    formats: Iterable[str] = FORMATS,
    title: str = "Selected area",
) -> list[Path]:
    folder.mkdir(parents=True, exist_ok=True)
    written = []
    for name in formats:
        if name in TEXT_WRITERS:
            filename, make = TEXT_WRITERS[name]
            path = folder / filename
            path.write_text(make(analysis), encoding="utf-8", newline="\n")
        else:
            # matplotlib and openpyxl are optional, so they load only here.
            from solarsight.exports import report

            path = folder / {"xlsx": "roofs.xlsx", "png": "map.png", "pdf": "report.pdf"}[name]
            if name == "xlsx":
                report.write_workbook(analysis, money, path)
            elif name == "png":
                report.write_map(analysis, path, title)
            else:
                report.write_report(analysis, money, path, title)
        written.append(path)
    return written
