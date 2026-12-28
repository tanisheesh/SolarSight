import type { FeatureCollection, MultiPolygon, Polygon } from "geojson";
import type { RoofCollection } from "@/lib/analysis";
import { type Estimate, roofLabel } from "@/lib/estimate";
import { MEASURE_LABELS, MEASURES, show } from "@/lib/measures";

/** Cost and capacity follow the energy, so a map of them would look the same. */
export const LAYERS = {
  energy: MEASURE_LABELS.energy,
  area: MEASURE_LABELS.area,
  yield: MEASURE_LABELS.yield,
  shade: MEASURE_LABELS.shade,
  height: MEASURE_LABELS.height,
  clouds: MEASURE_LABELS.clouds,
  green: MEASURE_LABELS.green,
  score: MEASURE_LABELS.score,
  payback: MEASURE_LABELS.payback,
} as const;
export type Layer = keyof typeof LAYERS;

/** One hue from little to much. In dark mode the bright end stands for much. */
export const RAMPS = {
  light: ["#f3d3a2", "#d4852a", "#6b2f05"],
  dark: ["#5a3a17", "#c97a1e", "#ffe2ad"],
} as const;
export const NO_DATA = { light: "#c9c4bc", dark: "#4a4641" } as const;

/** Energy differs by a factor of a thousand between roofs, so its colours follow the logarithm. */
function measure(roof: Estimate, layer: Layer): number | null {
  const value = MEASURES[layer].read(roof);
  return layer === "energy" && value !== null ? Math.log10(Math.max(value, 1)) : value;
}

function label(value: number, layer: Layer): string {
  return MEASURES[layer].format(layer === "energy" ? 10 ** value : value);
}

interface ColoredRoof {
  id: string;
  value: number;
  label: string;
}

export interface Colored {
  /** The roofs, with `value` from 0 to 1, or -1 without data, and a `label` to show on hover. */
  collection: FeatureCollection<Polygon | MultiPolygon, ColoredRoof>;
  low: string;
  high: string;
}

export function colorRoofs(
  collection: RoofCollection,
  roofs: readonly Estimate[],
  layer: Layer,
  visible: ReadonlySet<string>,
): Colored {
  const values = roofs.map((roof) => measure(roof, layer));
  const known = values.filter((value) => value !== null);
  const low = known.reduce((a, b) => Math.min(a, b), Infinity);
  const high = known.reduce((a, b) => Math.max(a, b), -Infinity);
  const range = high - low || 1;
  return {
    collection: {
      type: "FeatureCollection",
      features: collection.features.flatMap(({ type, geometry }, index) => {
        const roof = roofs[index];
        if (!roof || !visible.has(roof.id)) return [];
        const value = values[index] ?? null;
        const share = value === null ? -1 : (value - low) / range;
        const text = `${roofLabel(roof)}: ${show(roof, layer)}`;
        return [{ type, geometry, properties: { id: roof.id, value: share, label: text } }];
      }),
    },
    low: known.length ? label(low, layer) : "no data",
    high: known.length ? label(high, layer) : "no data",
  };
}
