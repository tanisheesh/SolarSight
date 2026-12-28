import { CLASSES, type Estimate } from "@/lib/estimate";
import {
  formatEnergy,
  formatPercent,
  formatPower,
  formatRupees,
  formatWhole,
  formatYears,
} from "@/lib/format";

export interface Measure {
  label: string;
  read: (roof: Estimate) => number | null;
  format: (value: number) => string;
}

/** Everything that is known about each roof as one number. */
export const MEASURES = {
  energy: { label: "Energy per year", read: (roof) => roof.annual_kwh, format: formatEnergy },
  capacity: { label: "Panel capacity", read: (roof) => roof.capacity_kw, format: formatPower },
  area: {
    label: "Roof area",
    read: (roof) => roof.roof_area_m2,
    format: (value) => `${formatWhole(value)} m²`,
  },
  yield: {
    label: "Energy per kW",
    read: (roof) => roof.yield_kwh_per_kw,
    format: (value) => `${formatWhole(value)} kWh`,
  },
  shade: { label: "Lost to shade", read: (roof) => roof.shading_loss, format: formatPercent },
  height: {
    label: "Building height",
    read: (roof) => roof.height_m,
    format: (value) => `${value.toFixed(1)} m`,
  },
  clouds: {
    label: "Cloudy satellite views",
    read: (roof) => roof.cloud_frequency,
    format: formatPercent,
  },
  green: {
    label: "Greenery within 10 m (NDVI)",
    read: (roof) => roof.ndvi_nearby,
    format: (value) => value.toFixed(2),
  },
  score: {
    label: "Published score",
    read: (roof) => roof.paper_score,
    format: (value) => value.toFixed(3),
  },
  cost: { label: "Cost", read: (roof) => roof.cost, format: formatRupees },
  payback: { label: "Payback", read: (roof) => roof.payback, format: formatYears },
} as const satisfies Record<string, Measure>;

export type MeasureName = keyof typeof MEASURES;

export const MEASURE_LABELS = Object.fromEntries(
  Object.entries(MEASURES).map(([name, { label }]) => [name, label]),
) as Record<MeasureName, string>;

export function show(roof: Estimate, name: MeasureName): string {
  const { read, format }: Measure = MEASURES[name];
  const value = read(roof);
  if (value === null) return name === "payback" ? "never" : "unknown";
  return format(value);
}

export function classLabel(roof: Estimate): string {
  return roof.score_class === null ? "unknown" : CLASSES[roof.score_class];
}
