import type { RoofCollection } from "@/lib/analysis";
import type { Estimate } from "@/lib/estimate";
import { formatEnergy, formatPercent } from "@/lib/format";

export const LAYERS = {
  energy: "Energy per year",
  shade: "Lost to shade",
  clouds: "Cloudy satellite views",
  score: "Published score",
} as const;
export type Layer = keyof typeof LAYERS;

/** One hue from little to much. In dark mode the bright end stands for much. */
export const RAMPS = {
  light: ["#f3d3a2", "#d4852a", "#6b2f05"],
  dark: ["#5a3a17", "#c97a1e", "#ffe2ad"],
} as const;
export const NO_DATA = { light: "#c9c4bc", dark: "#4a4641" } as const;

function measure(roof: Estimate, layer: Layer): number | null {
  if (layer === "energy") return roof.annual_kwh > 0 ? Math.log10(roof.annual_kwh) : null;
  if (layer === "shade") return roof.shading_loss;
  return layer === "clouds" ? roof.cloud_frequency : roof.paper_score;
}

function label(value: number, layer: Layer): string {
  if (layer === "energy") return formatEnergy(10 ** value);
  return layer === "score" ? value.toFixed(2) : formatPercent(value, 0);
}

export interface Colored {
  /** The roofs, with `value` from 0 to 1, or -1 without data. */
  collection: RoofCollection;
  low: string;
  high: string;
}

export function colorRoofs(
  collection: RoofCollection,
  roofs: readonly Estimate[],
  layer: Layer,
): Colored {
  const values = roofs.map((roof) => measure(roof, layer));
  const known = values.filter((value) => value !== null);
  const low = known.reduce((a, b) => Math.min(a, b), Infinity);
  const high = known.reduce((a, b) => Math.max(a, b), -Infinity);
  const range = high - low || 1;
  return {
    collection: {
      type: "FeatureCollection",
      features: collection.features.map((feature, index) => {
        const value = values[index] ?? null;
        const share = value === null ? -1 : (value - low) / range;
        return { ...feature, properties: { ...feature.properties, value: share } };
      }),
    },
    low: known.length ? label(low, layer) : "no data",
    high: known.length ? label(high, layer) : "no data",
  };
}
