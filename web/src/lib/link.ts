import type { Analysis, AreaRequest } from "@/lib/analysis";

/** The area in an address such as /app?area=80.04,12.82,80.05,12.826&year=2025, or null. */
export function readLink(search: string): AreaRequest | null {
  const query = new URLSearchParams(search);
  const corners = (query.get("area") ?? "").split(",").map((part) => (part ? Number(part) : NaN));
  const [west, south, east, north] = corners;
  if (corners.length !== 4 || !corners.every(Number.isFinite)) return null;
  if (west === undefined || south === undefined || east === undefined || north === undefined) {
    return null;
  }
  const optional = (name: string) => {
    const text = query.get(name);
    return text && Number.isFinite(Number(text)) ? Number(text) : undefined;
  };
  return { box: { west, south, east, north }, year: optional("year"), tilt: optional("tilt") };
}

export function toLink({ bbox, solar, panels }: Analysis): string {
  const { west, south, east, north } = bbox;
  const tilt = panels.tilt_degrees === null ? "" : `&tilt=${panels.tilt_degrees}`;
  return `?area=${[west, south, east, north].join(",")}&year=${solar.weather_year}${tilt}`;
}
