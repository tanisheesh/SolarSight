import type { Analysis } from "@/lib/analysis";
import { type Estimate, roofLabel } from "@/lib/estimate";
import { classLabel } from "@/lib/measures";
import { type Cell, escapeXml, type Row } from "@/lib/table";

const COLUMNS: readonly [string, (roof: Estimate) => Cell][] = [
  ["Rank", (roof) => roof.rank],
  ["Building ID", (roof) => roof.id],
  ["Name", (roof) => roof.name],
  ["Footprint source", (roof) => roof.source],
  ["Roof area (m2)", (roof) => roof.roof_area_m2],
  ["Panels", (roof) => roof.panels],
  ["Capacity (kW)", (roof) => Number(roof.capacity_kw.toFixed(2))],
  ["Energy (kWh/year)", (roof) => Math.round(roof.annual_kwh)],
  ["Energy per kW (kWh/year)", (roof) => roof.yield_kwh_per_kw],
  ["Shading loss (share)", (roof) => roof.shading_loss],
  ["Height (m)", (roof) => roof.height_m],
  ["Cloudy views (share)", (roof) => roof.cloud_frequency],
  ["NDVI within 10 m", (roof) => roof.ndvi_nearby],
  ["Cost (INR)", (roof) => Math.round(roof.cost)],
  ["Payback (years)", (roof) => (roof.payback === null ? null : Number(roof.payback.toFixed(1)))],
  ["Net gain over the lifetime (INR)", (roof) => Math.round(roof.lifetimeNet)],
  ["CO2 avoided (t/year)", (roof) => Number(roof.co2Tonnes.toFixed(2))],
  [
    "Score of the published method",
    (roof) => (roof.paper_score === null ? null : Number(roof.paper_score.toFixed(3))),
  ],
  ["Class of that score", classLabel],
];

export function roofRows(roofs: readonly Estimate[]): Row[] {
  return [
    COLUMNS.map(([heading]) => heading),
    ...roofs.map((roof) => COLUMNS.map(([, read]) => read(roof))),
  ];
}

export function toGeoJson(analysis: Analysis, roofs: readonly Estimate[]): string {
  const features = analysis.buildings.features.map((feature, index) => ({
    ...feature,
    properties: roofs[index],
  }));
  return JSON.stringify({ type: "FeatureCollection", features });
}

export function toKml(analysis: Analysis, roofs: readonly Estimate[]): string {
  const marks = analysis.buildings.features.map(({ geometry }, index) => {
    const roof = roofs[index];
    if (!roof) return "";
    const polygons = geometry.type === "Polygon" ? [geometry.coordinates] : geometry.coordinates;
    const shapes = polygons.map((rings) => {
      const parts = rings.map((ring, position) => {
        const kind = position === 0 ? "outerBoundaryIs" : "innerBoundaryIs";
        const line = ring.map((point) => `${point[0]},${point[1]}`).join(" ");
        return `<${kind}><LinearRing><coordinates>${line}</coordinates></LinearRing></${kind}>`;
      });
      return `<Polygon>${parts.join("")}</Polygon>`;
    });
    const text = `${Math.round(roof.annual_kwh)} kWh per year from ${roof.capacity_kw.toFixed(1)} kW`;
    return `<Placemark><name>${escapeXml(roofLabel(roof))}</name><description>${text}</description><MultiGeometry>${shapes.join("")}</MultiGeometry></Placemark>`;
  });
  return `<?xml version="1.0" encoding="UTF-8"?>\n<kml xmlns="http://www.opengis.net/kml/2.2"><Document><name>SolarSight</name>${marks.join("")}</Document></kml>\n`;
}
