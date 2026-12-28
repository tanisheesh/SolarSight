import { strToU8, zipSync } from "fflate";
import type { Analysis, Climate, LandAnalysis, Seasons, Solar } from "@/lib/analysis";
import { type Assumptions, type Estimate, roofLabel, sumUp } from "@/lib/estimate";
import { roofRows, toGeoJson, toKml } from "@/lib/export";
import { MEASURES, type MeasureName } from "@/lib/measures";
import { MONTHS } from "@/lib/months";
import { describe } from "@/lib/stats";
import { type Row, toCsvText } from "@/lib/table";
import { toXlsx } from "@/lib/xlsx";

export interface OutputFile {
  name: string;
  /** What is in it, in a few words. */
  about: string;
  type: string;
  content: () => string | Uint8Array<ArrayBuffer>;
}

export function csvFile(name: string, about: string, rows: () => readonly Row[]): OutputFile {
  return { name, about, type: "text/csv", content: () => toCsvText(rows()) };
}

export function monthRows(solar: Solar, climate: Climate, seasons: Seasons | null): Row[] {
  return [
    [
      "Month",
      "Energy per kW (kWh)",
      "Sunlight on flat ground (kWh/m2)",
      "Sunlight on the panels (kWh/m2)",
      "Air temperature (C)",
      "Cloudy views (share)",
      "Satellite views",
      "Surface temperature by day (C)",
    ],
    ...MONTHS.map((month, index) => [
      month,
      solar.monthly_yield_kwh_per_kw[index] ?? null,
      climate.monthly_ghi_kwh_m2[index] ?? null,
      climate.monthly_plane_kwh_m2[index] ?? null,
      climate.monthly_temperature_c[index] ?? null,
      seasons?.cloudy_share[index] ?? null,
      seasons?.views[index] ?? null,
      seasons?.surface_temperature_c[index] ?? null,
    ]),
  ];
}

export function yearRows({ years, yearly_ghi_kwh_m2: sunlight }: Climate): Row[] {
  return [
    ["Year", "Sunlight on flat ground (kWh/m2)"],
    ...years.map((year, index) => [year, sunlight[index] ?? null]),
  ];
}

export function shadeRows(roofs: readonly Estimate[]): Row[] {
  const labels = new Map(roofs.map((roof) => [roof.id, roofLabel(roof)]));
  return [
    ["Roof", "Building ID", "Lost to shade (share)", "Cause", "Cause ID", "Height (m)", "Share"],
    ...roofs.flatMap((roof) =>
      roof.shaded_by.map((cause) => [
        roofLabel(roof),
        roof.id,
        roof.shading_loss,
        cause.name || (labels.get(cause.id) ?? "Building outside the area"),
        cause.id,
        cause.height_m,
        cause.share,
      ]),
    ),
  ];
}

export function statisticRows(roofs: readonly Estimate[]): Row[] {
  const names = Object.keys(MEASURES) as MeasureName[];
  return [
    ["Measure", "Roofs", "Unknown", "Lowest", "25%", "Median", "Mean", "75%", "Highest", "SD"],
    ...names.map((name) => {
      const found = describe(roofs.map(MEASURES[name].read));
      if (!found) return [MEASURES[name].label, 0, roofs.length];
      const { count, missing, min, lowerQuarter, median, mean, upperQuarter, max, deviation } =
        found;
      const numbers = [min, lowerQuarter, median, mean, upperQuarter, max, deviation];
      return [
        MEASURES[name].label,
        count,
        missing,
        ...numbers.map((value) => Number(value.toPrecision(6))),
      ];
    }),
  ];
}

export function summaryRows(
  analysis: Analysis,
  roofs: readonly Estimate[],
  assumptions: Assumptions,
): Row[] {
  const totals = sumUp(roofs, assumptions);
  const { bbox, solar } = analysis;
  return [
    ["Name", "Value"],
    ["West, south, east, north", [bbox.west, bbox.south, bbox.east, bbox.north].join(", ")],
    ["Area (km2)", analysis.area_km2],
    ["Analysed on", analysis.generated_on],
    ["Roofs", totals.roofs],
    ["Panels", totals.panels],
    ["Capacity (kW)", Math.round(totals.capacityKw)],
    ["Energy in a typical year (kWh)", Math.round(totals.annualKwh)],
    ["Energy in a dim year, 1 in 10 (kWh)", Math.round(totals.annualKwh * solar.low_year_factor)],
    ["Lost to shade (share)", Number(totals.shadingLoss.toFixed(4))],
    ["Cost (INR)", Math.round(totals.cost)],
    ["Payback (years)", totals.payback === null ? "never" : Number(totals.payback.toFixed(1))],
    ["CO2 avoided (t/year)", Math.round(totals.co2Tonnes)],
    ["Assumed: usable part of a roof", assumptions.usableFraction],
    ["Assumed: panel power (W)", assumptions.moduleWatts],
    ["Assumed: panel tilt (degrees)", solar.tilt_degrees],
    ["Assumed: price per kW (INR)", assumptions.costPerKw],
    ["Assumed: value of one kWh (INR)", assumptions.tariff],
    ["Assumed: upkeep per year (share of the price)", assumptions.maintenance],
    ["Assumed: loss of strength per year", assumptions.degradation],
    ["Assumed: lifetime (years)", assumptions.lifetimeYears],
    ["Assumed: CO2 of grid power (kg/kWh)", assumptions.co2KgPerKwh],
    ["Sunlight", `NASA POWER, hours of ${solar.weather_year}, level of ${solar.climate_years}`],
  ];
}

/** Everything about one analysis, each part as its own file. */
export function filesOf(
  analysis: Analysis,
  roofs: readonly Estimate[],
  assumptions: Assumptions,
): OutputFile[] {
  const months = () => monthRows(analysis.solar, analysis.climate, analysis.seasons);
  const summary = () => summaryRows(analysis, roofs, assumptions);
  return [
    csvFile("roofs.csv", "All numbers of every roof", () => roofRows(roofs)),
    {
      name: "roofs.xlsx",
      about: "Excel: roofs, summary, months, shade and statistics",
      type: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
      content: () =>
        toXlsx([
          { name: "Roofs", rows: roofRows(roofs) },
          { name: "Summary", rows: summary() },
          { name: "Months", rows: months() },
          { name: "Shade", rows: shadeRows(roofs) },
          { name: "Statistics", rows: statisticRows(roofs) },
        ]),
    },
    {
      name: "roofs.geojson",
      about: "Outlines and numbers for QGIS and other map programs",
      type: "application/geo+json",
      content: () => toGeoJson(analysis, roofs),
    },
    {
      name: "roofs.kml",
      about: "Outlines for Google Earth",
      type: "application/vnd.google-earth.kml+xml",
      content: () => toKml(analysis, roofs),
    },
    csvFile("summary.csv", "Totals and all assumptions", summary),
    csvFile("months.csv", "Energy, sunlight, clouds and temperature by month", months),
    csvFile("years.csv", "Sunlight of every year since 2001", () => yearRows(analysis.climate)),
    csvFile("shade.csv", "Which building shades which roof", () => shadeRows(roofs)),
    csvFile("statistics.csv", "Median, quarters and range of every number", () =>
      statisticRows(roofs),
    ),
    {
      name: "analysis.json",
      about: "The whole analysis. “Open a file” brings it back later",
      type: "application/json",
      content: () => JSON.stringify(analysis),
    },
  ];
}

export function coverFile({ cover }: LandAnalysis): OutputFile {
  return csvFile("land-cover.csv", "What covers the ground", () => [
    ["Ground", "Area (km2)", "Not steep (km2)"],
    ...cover.map(({ name, area_km2, gentle_km2 }) => [name, area_km2, gentle_km2]),
  ]);
}

export function zipOf(files: readonly OutputFile[]): OutputFile {
  return {
    name: "solarsight.zip",
    about: "All files in one",
    type: "application/zip",
    content: () =>
      zipSync(
        Object.fromEntries(
          files.map(({ name, content }) => {
            const data = content();
            return [name, typeof data === "string" ? strToU8(data) : data];
          }),
        ),
      ),
  };
}

export function saveBlob(name: string, blob: Blob): void {
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = name;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export function save({ name, type, content }: OutputFile): void {
  saveBlob(name, new Blob([content()], { type }));
}
