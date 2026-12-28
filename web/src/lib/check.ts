import type { Position } from "geojson";
import type { Analysis } from "@/lib/analysis";
import { metersBetween } from "@/lib/area";
import type { Estimate } from "@/lib/estimate";
import { parseCsv } from "@/lib/table";

/** A point this far from the middle of a roof still belongs to it when it is inside no roof. */
const NEAR_M = 25;

export interface Pair {
  roof: Estimate;
  measured: number;
  estimated: number;
}

export interface Comparison {
  /** What was compared: the yearly energy of a system, or that of one kilowatt. */
  unit: "kWh" | "kWh per kW";
  pairs: Pair[];
  unmatched: number;
  meanDifference: number;
  meanAbsoluteDifference: number;
  rootMeanSquare: number;
  correlation: number | null;
}

function inRing([x = 0, y = 0]: Position, ring: readonly Position[]): boolean {
  let inside = false;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const [xi = 0, yi = 0] = ring[i] ?? [];
    const [xj = 0, yj = 0] = ring[j] ?? [];
    if (yi > y !== yj > y && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) inside = !inside;
  }
  return inside;
}

function middle(ring: readonly Position[]): Position {
  const sum = (axis: 0 | 1) => ring.reduce((total, point) => total + (point[axis] ?? 0), 0);
  return [sum(0) / ring.length, sum(1) / ring.length];
}

function roofAt(point: Position, analysis: Analysis, roofs: readonly Estimate[]) {
  let nearest: Estimate | undefined;
  let distance = NEAR_M;
  for (const [index, { geometry }] of analysis.buildings.features.entries()) {
    const parts = geometry.type === "Polygon" ? [geometry.coordinates] : geometry.coordinates;
    for (const [outline = []] of parts) {
      if (inRing(point, outline)) return roofs[index];
      const away = metersBetween(point, middle(outline));
      if (away < distance) {
        distance = away;
        nearest = roofs[index];
      }
    }
  }
  return nearest;
}

function correlationOf(pairs: readonly Pair[]): number | null {
  const mean = (read: (pair: Pair) => number) =>
    pairs.reduce((sum, pair) => sum + read(pair), 0) / pairs.length;
  const x = mean((pair) => pair.measured);
  const y = mean((pair) => pair.estimated);
  let [xy, xx, yy] = [0, 0, 0];
  for (const { measured, estimated } of pairs) {
    xy += (measured - x) * (estimated - y);
    xx += (measured - x) ** 2;
    yy += (estimated - y) ** 2;
  }
  return pairs.length > 2 && xx > 0 && yy > 0 ? xy / Math.sqrt(xx * yy) : null;
}

/** Compare a CSV with measured energy to the estimates. Each row names a roof or a position. */
export function compare(text: string, analysis: Analysis, roofs: readonly Estimate[]): Comparison {
  const [head = [], ...rows] = parseCsv(text);
  const names = head.map((name) => name.trim().toLowerCase());
  const column = (name: string) => names.indexOf(name);
  const [id, latitude, longitude] = [column("id"), column("latitude"), column("longitude")];
  const perKw = column("annual_kwh") < 0;
  const value = perKw ? column("kwh_per_kw") : column("annual_kwh");
  if (value < 0) throw new Error("The file needs a column annual_kwh or kwh_per_kw.");
  if (id < 0 && (latitude < 0 || longitude < 0)) {
    throw new Error("The file needs a column id, or the columns latitude and longitude.");
  }

  const byId = new Map(roofs.map((roof) => [roof.id, roof]));
  const number = (row: string[], index: number) => {
    const cell = row[index]?.trim();
    return cell ? Number(cell) : NaN;
  };
  const pairs: Pair[] = [];
  for (const row of rows) {
    const measured = number(row, value);
    const point = [number(row, longitude), number(row, latitude)];
    const roof =
      byId.get(row[id]?.trim() ?? "") ??
      (point.every(Number.isFinite) ? roofAt(point, analysis, roofs) : undefined);
    if (roof && Number.isFinite(measured) && measured > 0) {
      const estimated = perKw ? roof.yield_kwh_per_kw : roof.annual_kwh;
      pairs.push({ roof, measured, estimated });
    }
  }
  if (!pairs.length) throw new Error("No row of the file belongs to a roof of this area.");
  const mean = (read: (pair: Pair) => number) =>
    pairs.reduce((sum, pair) => sum + read(pair), 0) / pairs.length;
  const off = ({ measured, estimated }: Pair) => estimated / measured - 1;
  return {
    unit: perKw ? "kWh per kW" : "kWh",
    pairs,
    unmatched: rows.length - pairs.length,
    meanDifference: mean(off),
    meanAbsoluteDifference: mean((pair) => Math.abs(off(pair))),
    rootMeanSquare: Math.sqrt(mean(({ measured, estimated }) => (estimated - measured) ** 2)),
    correlation: correlationOf(pairs),
  };
}
