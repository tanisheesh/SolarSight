import type { Analysis } from "@/lib/analysis";
import { type Estimate, roofLabel } from "@/lib/estimate";

const COLUMNS: readonly [string, (roof: Estimate) => string | number | null][] = [
  ["Rank", (roof) => roof.rank],
  ["Building ID", (roof) => roof.id],
  ["Name", (roof) => roof.name],
  ["Footprint source", (roof) => roof.source],
  ["Roof area (m2)", (roof) => roof.roof_area_m2],
  ["Panels", (roof) => roof.panels],
  ["Capacity (kW)", (roof) => Number(roof.capacity_kw.toFixed(2))],
  ["Energy (kWh/year)", (roof) => Math.round(roof.annual_kwh)],
  ["Shading loss (share)", (roof) => roof.shading_loss],
  ["Height (m)", (roof) => roof.height_m],
  ["Cost (INR)", (roof) => Math.round(roof.cost)],
  ["Payback (years)", (roof) => (roof.payback === null ? null : Number(roof.payback.toFixed(1)))],
  ["Score of the published method", (roof) => roof.paper_score],
];

/** Names come from a public map. A leading = would run as a formula in a spreadsheet. */
function cell(value: string | number | null): string {
  if (typeof value !== "string") return value === null ? "" : String(value);
  const safe = /^[=+\-@\t\r]/.test(value) ? `'${value}` : value;
  return /[",\n]/.test(safe) ? `"${safe.replaceAll('"', '""')}"` : safe;
}

export function toCsv(roofs: readonly Estimate[]): string {
  const lines = roofs.map((roof) => COLUMNS.map(([, read]) => cell(read(roof))).join(","));
  return [COLUMNS.map(([heading]) => heading).join(","), ...lines].join("\n") + "\n";
}

export function toGeoJson(analysis: Analysis, roofs: readonly Estimate[]): string {
  const features = analysis.buildings.features.map((feature, index) => ({
    ...feature,
    properties: roofs[index],
  }));
  return JSON.stringify({ type: "FeatureCollection", features });
}

function escapeXml(text: string): string {
  return text.replaceAll("&", "&amp;").replaceAll("<", "&lt;").replaceAll(">", "&gt;");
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

export function download(filename: string, type: string, content: string): void {
  const url = URL.createObjectURL(new Blob([content], { type }));
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
