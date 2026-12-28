"""Command line: `solarsight run --bbox west,south,east,north --out runs/my-area`."""

import argparse
import sys
from pathlib import Path

from pydantic import ValidationError

from solarsight.errors import SolarSightError
from solarsight.exports.files import FORMATS, write_all
from solarsight.models import BBox, MoneyAssumptions, PanelAssumptions
from solarsight.pipeline import LiveSources, analyse
from solarsight.settings import get_settings
from solarsight.sources.http import JsonClient


def parse_bbox(text: str) -> BBox:
    try:
        west, south, east, north = (float(part) for part in text.split(","))
        return BBox(west=west, south=south, east=east, north=north)
    except (ValueError, ValidationError) as error:
        raise argparse.ArgumentTypeError(
            "use west,south,east,north in degrees, for example 80.04,12.82,80.05,12.826"
        ) from error


def build_parser() -> argparse.ArgumentParser:
    panels, money = PanelAssumptions(), MoneyAssumptions()
    parser = argparse.ArgumentParser(prog="solarsight", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("run", help="analyse one area and save the results")
    run.add_argument("--bbox", type=parse_bbox, required=True, metavar="W,S,E,N")
    run.add_argument("--out", type=Path, required=True, help="folder for the results")
    run.add_argument("--formats", nargs="+", choices=FORMATS, default=list(FORMATS))
    run.add_argument("--title", default="Selected area", help="name of the area in the report")
    run.add_argument("--usable-fraction", type=float, default=panels.usable_fraction)
    run.add_argument("--tilt", type=float, default=None, help="degrees, default: from the latitude")
    run.add_argument("--year", type=int, default=None, help="weather, default: the last full year")
    run.add_argument("--cost-per-kw", type=float, default=money.cost_per_kw)
    run.add_argument("--tariff", type=float, default=money.tariff_per_kwh)
    study = commands.add_parser("study", help="repeat the study of docs/PROTOCOL.md")
    study.add_argument("--out", type=Path, default=Path("results"))
    return parser


def main(arguments: list[str] | None = None) -> int:
    args = build_parser().parse_args(arguments)
    settings = get_settings()
    client = JsonClient(settings.http_user_agent, settings.http_timeout_seconds)
    try:
        if args.command == "study":
            from solarsight.study import run_study

            run_study(args.out, settings, client)
            return 0
        panels = PanelAssumptions(usable_fraction=args.usable_fraction, tilt_degrees=args.tilt)
        money = MoneyAssumptions(cost_per_kw=args.cost_per_kw, tariff_per_kwh=args.tariff)
        sources = LiveSources(settings, client)
        analysis = analyse(args.bbox, sources, settings, panels, year=args.year)
        for path in write_all(analysis, money, args.out, args.formats, args.title):
            print(path)
        for warning in analysis.warnings:
            print(f"note: {warning}", file=sys.stderr)
        totals = analysis.totals
        print(
            f"{totals.buildings} roofs, {totals.capacity_kw:,.0f} kW, "
            f"{totals.annual_kwh / 1e6:,.2f} GWh per year, {analysis.seconds['total']:.1f} s"
        )
    except (SolarSightError, ValidationError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    finally:
        client.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
