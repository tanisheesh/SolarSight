"""Excel workbook, PNG map and PDF report."""

from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")

import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.colors import LinearSegmentedColormap, LogNorm
from openpyxl import Workbook
from openpyxl.styles import Font
from openpyxl.utils import get_column_letter

from solarsight.exports.tables import HEADINGS, rows, safe_cell
from solarsight.models import Analysis, MoneyAssumptions
from solarsight.money import money

INK, QUIET, LINE = "#231a10", "#6b5d4d", "#ddd3c6"
AMBER = LinearSegmentedColormap.from_list("amber", ["#f6dcb4", "#d98a2b", "#6b2f05"])
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
CREDIT = "Buildings: OpenStreetMap (ODbL), Google Open Buildings. Sunlight: NASA POWER."
PAGE = (8.27, 11.69)  # A4 in inches
TOP_ROWS = 20


def summary_lines(analysis: Analysis, assumptions: MoneyAssumptions) -> list[tuple[str, str]]:
    totals, solar = analysis.totals, analysis.solar
    result = money(totals.capacity_kw, totals.annual_kwh, assumptions)
    payback = "never" if result.payback_years is None else f"{result.payback_years:.1f} years"
    lines = [
        ("Area", f"{analysis.area_km2:.2f} km2"),
        ("Roofs", f"{totals.buildings:,}"),
        ("Roof area", f"{totals.roof_area_m2:,.0f} m2"),
        ("Panels", f"{totals.panels:,} of {analysis.panels.module_watts:.0f} W"),
        ("Capacity", f"{totals.capacity_kw:,.0f} kW"),
        ("Energy in a typical year", f"{totals.annual_kwh:,.0f} kWh"),
        ("Energy in a dim year (1 in 10)", f"{totals.annual_kwh * solar.low_year_factor:,.0f} kWh"),
        ("Yield without shade", f"{solar.yield_kwh_per_kw:,.0f} kWh per kW and year"),
        ("Lost to shade", f"{totals.shading_loss:.1%}"),
        ("Roofs without height data (no shade)", f"{totals.without_height:,}"),
        ("Cost", f"INR {result.cost:,.0f}"),
        ("Payback", payback),
        ("CO2 avoided", f"{result.co2_tonnes_per_year:,.0f} t per year"),
    ]
    if analysis.sky and analysis.sky.cloud_frequency is not None:
        lines.append(
            (
                f"Cloudy satellite views in {analysis.sky.year}",
                f"{analysis.sky.cloud_frequency:.0%}",
            )
        )
    return lines


def assumption_lines(analysis: Analysis, assumptions: MoneyAssumptions) -> list[tuple[str, str]]:
    panels, solar = analysis.panels, analysis.solar
    return [
        ("Usable part of a roof", f"{panels.usable_fraction:.0%}"),
        ("Panel tilt", f"{solar.tilt_degrees:.0f} degrees"),
        ("Panel area per usable area", f"{solar.row_density:.0%}"),
        ("System loss without shade", f"{panels.system_loss:.1%}"),
        ("Price per kW", f"INR {assumptions.cost_per_kw:,.0f}"),
        ("Value of one kWh", f"INR {assumptions.tariff_per_kwh:.2f}"),
        ("Upkeep per year", f"{assumptions.maintenance_fraction:.1%} of the price"),
        ("Loss of strength per year", f"{assumptions.degradation_per_year:.1%}"),
        ("CO2 of grid power", f"{assumptions.co2_kg_per_kwh:.2f} kg per kWh"),
        ("Sunlight", f"NASA POWER, hours of {solar.weather_year}, level of {solar.climate_years}"),
    ]


def write_workbook(analysis: Analysis, assumptions: MoneyAssumptions, path: Path) -> None:
    book = Workbook()
    sheet = book.active
    sheet.title = "Roofs"
    extra = ["Cost (INR)", "Payback (years)", "CO2 avoided (t/year)"]
    sheet.append([*HEADINGS.values(), *extra])
    for row in rows(analysis):
        result = money(row["capacity_kw"], row["annual_kwh"], assumptions)
        payback = None if result.payback_years is None else round(result.payback_years, 1)
        cells = [safe_cell(row[key]) for key in HEADINGS]
        sheet.append([*cells, round(result.cost), payback, round(result.co2_tonnes_per_year, 1)])
    for index, heading in enumerate([*HEADINGS.values(), *extra], start=1):
        sheet.cell(1, index).font = Font(bold=True)
        sheet.column_dimensions[get_column_letter(index)].width = max(12, len(heading) + 2)
    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = sheet.dimensions
    for title, lines in (
        ("Summary", summary_lines(analysis, assumptions)),
        ("Assumptions", assumption_lines(analysis, assumptions)),
    ):
        page = book.create_sheet(title)
        for line in lines:
            page.append(line)
        page.column_dimensions["A"].width, page.column_dimensions["B"].width = 38, 52
    book.save(path)


def _draw_map(axes: Any, analysis: Analysis) -> None:
    table = gpd.GeoDataFrame.from_features(analysis.buildings["features"], crs=4326)
    table = table.to_crs(analysis.bbox.utm_epsg)
    low, high = table.annual_kwh.min(), table.annual_kwh.max()
    table.plot(
        ax=axes,
        column="annual_kwh",
        cmap=AMBER,
        norm=LogNorm(max(low, 1), max(high, low + 1, 2)),
        edgecolor="white",
        linewidth=0.3,
        legend=True,
        legend_kwds={"label": "kWh per year", "shrink": 0.6},
    )
    west, south, _, _ = table.total_bounds
    axes.plot([west, west + 100], [south - 20, south - 20], color=INK, linewidth=2)
    axes.text(west, south - 28, "100 m", color=INK, fontsize=8, va="top")
    axes.set_axis_off()


def write_map(analysis: Analysis, path: Path, title: str) -> None:
    figure, axes = plt.subplots(figsize=(10, 8), layout="constrained")
    _draw_map(axes, analysis)
    axes.set_title(f"Solar energy per roof, {title}", color=INK, loc="left")
    figure.text(0.01, 0.005, CREDIT, color=QUIET, fontsize=7)
    figure.savefig(path, dpi=200)
    plt.close(figure)


def _draw_lines(axes: Any, title: str, lines: list[tuple[str, str]]) -> None:
    axes.set_axis_off()
    axes.set_title(title, color=INK, loc="left", fontsize=11, fontweight="bold")
    for index, (name, value) in enumerate(lines):
        height = 1 - (index + 1) / (len(lines) + 1)
        axes.text(0, height, name, color=QUIET, fontsize=8.5, transform=axes.transAxes)
        axes.text(1, height, value, color=INK, fontsize=8.5, ha="right", transform=axes.transAxes)


def _draw_months(axes: Any, analysis: Analysis) -> None:
    axes.bar(MONTHS, analysis.solar.monthly_yield_kwh_per_kw, color="#b45309", width=0.7)
    axes.set_title("Energy per kW and month (kWh)", color=INK, loc="left", fontsize=11)
    axes.spines[["top", "right", "left"]].set_visible(False)
    axes.tick_params(length=0, labelsize=8, colors=QUIET)
    axes.grid(axis="y", color=LINE, linewidth=0.6)
    axes.set_axisbelow(True)


def _draw_table(axes: Any, analysis: Analysis, assumptions: MoneyAssumptions) -> None:
    body = []
    for row in rows(analysis)[:TOP_ROWS]:
        payback = money(row["capacity_kw"], row["annual_kwh"], assumptions).payback_years
        body.append(
            [
                row["rank"],
                (row["name"] or row["id"])[:34],
                f"{row['roof_area_m2']:,.0f}",
                f"{row['capacity_kw']:,.1f}",
                f"{row['annual_kwh']:,.0f}",
                "unknown" if row["shading_loss"] is None else f"{row['shading_loss']:.1%}",
                "never" if payback is None else f"{payback:.1f}",
            ]
        )
    heads = ["#", "Building", "Roof m2", "kW", "kWh/year", "Shade", "Payback (y)"]
    axes.set_axis_off()
    axes.set_title(f"The {len(body)} best roofs", color=INK, loc="left", fontsize=11)
    widths = [0.05, 0.37, 0.12, 0.1, 0.14, 0.1, 0.12]
    table = axes.table(body, colLabels=heads, colWidths=widths, loc="upper center")
    table.auto_set_font_size(False)
    table.set_fontsize(7.5)
    table.scale(1, 1.35)
    for (row_index, column), cell in table.get_celld().items():
        cell.set_edgecolor(LINE)
        cell.set_text_props(ha="left" if column == 1 else "right", color=INK)
        if row_index == 0:
            cell.set_text_props(fontweight="bold")


def _page() -> Any:
    figure = plt.figure(figsize=PAGE)
    figure.set_layout_engine("constrained", rect=(0.06, 0.04, 0.88, 0.92))
    return figure


def write_report(analysis: Analysis, assumptions: MoneyAssumptions, path: Path, title: str) -> None:
    with PdfPages(path) as pages:
        figure = _page()
        grid = figure.add_gridspec(3, 2, height_ratios=[5, 2.6, 1.8])
        figure.suptitle(f"Rooftop solar report: {title}", color=INK, fontsize=15)
        _draw_map(figure.add_subplot(grid[0, :]), analysis)
        _draw_lines(figure.add_subplot(grid[1, 0]), "Result", summary_lines(analysis, assumptions))
        _draw_lines(
            figure.add_subplot(grid[1, 1]), "Assumptions", assumption_lines(analysis, assumptions)
        )
        _draw_months(figure.add_subplot(grid[2, :]), analysis)
        pages.savefig(figure)
        plt.close(figure)

        figure = _page()
        grid = figure.add_gridspec(2, 1, height_ratios=[5, 2])
        _draw_table(figure.add_subplot(grid[0]), analysis, assumptions)
        notes = [
            "An estimate from satellite and map data, not a site survey.",
            "Every roof is treated as flat. Tanks, stairs and trees are not measured one by one;",
            "the usable part of the roof stands for them.",
            f"Made on {analysis.generated_on} with SolarSight.",
            *analysis.warnings,
            CREDIT,
        ]
        axes = figure.add_subplot(grid[1])
        axes.set_axis_off()
        axes.text(0, 1, "\n".join(notes), va="top", color=QUIET, fontsize=8.5, linespacing=1.6)
        pages.savefig(figure)
        plt.close(figure)
        pages.infodict()["Title"] = f"Rooftop solar report: {title}"


def equality_plot(values: np.ndarray, path: Path, labels: tuple[str, str]) -> None:
    """Scatter of two estimates of the same thing, with the line of equality."""
    figure, axes = plt.subplots(figsize=(5.5, 5.2), layout="constrained")
    low, high = values.min() * 0.95, values.max() * 1.05
    axes.plot([low, high], [low, high], color=QUIET, linewidth=1, linestyle="--")
    axes.scatter(values[:, 0], values[:, 1], s=42, color="#b45309", edgecolor="white")
    axes.set(xlim=(low, high), ylim=(low, high), xlabel=labels[0], ylabel=labels[1])
    axes.spines[["top", "right"]].set_visible(False)
    axes.tick_params(colors=QUIET)
    figure.savefig(path, dpi=160)
    plt.close(figure)
