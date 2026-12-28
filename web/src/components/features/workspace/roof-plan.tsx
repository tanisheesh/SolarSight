import type { Position } from "geojson";
import type { Analysis } from "@/lib/analysis";
import { metersBetween } from "@/lib/area";
import type { Estimate } from "@/lib/estimate";
import { colorRoofs } from "@/lib/layers";

const WIDTH = 1000;
const SHADES = ["fill-(--ramp-low)", "fill-(--ramp-middle)", "fill-(--ramp-high)"] as const;

interface RoofPlanProps {
  analysis: Analysis;
  roofs: readonly Estimate[];
  shown: readonly Estimate[];
}

/** The outlines of the roofs without a background map. It prints sharply and needs no WebGL. */
export function RoofPlan({ analysis, roofs, shown }: RoofPlanProps) {
  const { west, south, east, north } = analysis.bbox;
  const middle = (south + north) / 2;
  const wide = metersBetween([west, middle], [east, middle]);
  const high = metersBetween([west, south], [west, north]);
  const height = (WIDTH * high) / wide;
  const { collection } = colorRoofs(
    analysis.buildings,
    roofs,
    "energy",
    new Set(shown.map(({ id }) => id)),
  );
  const at = ([x = 0, y = 0]: Position) =>
    `${(((x - west) / (east - west)) * WIDTH).toFixed(1)},${(((north - y) / (north - south)) * height).toFixed(1)}`;
  const hundred = (100 / wide) * WIDTH;

  return (
    <svg
      viewBox={`-10 -10 ${WIDTH + 20} ${height + 60}`}
      role="img"
      aria-label={`Outlines of ${shown.length} roofs. Darker roofs give more energy.`}
      className="w-full"
    >
      {collection.features.map(({ geometry, properties }) => {
        const parts = geometry.type === "Polygon" ? [geometry.coordinates] : geometry.coordinates;
        const outline = parts
          .flat()
          .map((ring) => `M${ring.map(at).join("L")}Z`)
          .join("");
        const shade = SHADES[Math.min(Math.floor(properties.value * 3), 2)] ?? SHADES[0];
        return <path key={properties.id} d={outline} fillRule="evenodd" className={shade} />;
      })}
      <path d={`M0,${height + 20}H${hundred}`} className="fill-none stroke-ink" strokeWidth="3" />
      <text x={hundred + 10} y={height + 27} className="fill-ink text-[20px]">
        100 m
      </text>
    </svg>
  );
}
