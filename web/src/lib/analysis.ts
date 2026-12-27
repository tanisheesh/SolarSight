import type { FeatureCollection, MultiPolygon, Polygon } from "geojson";

export interface Box {
  west: number;
  south: number;
  east: number;
  north: number;
}

/** One roof, as the API sends it. A measure is null when its source had no data. */
export interface Roof {
  rank: number;
  id: string;
  name: string;
  source: string;
  panels: number;
  roof_area_m2: number;
  usable_area_m2: number;
  capacity_kw: number;
  annual_kwh: number;
  yield_kwh_per_kw: number;
  shading_loss: number | null;
  height_m: number | null;
  cloud_frequency: number | null;
  ndvi_nearby: number | null;
  paper_score: number | null;
}

export type RoofCollection = FeatureCollection<Polygon | MultiPolygon, Roof>;

export interface Analysis {
  bbox: Box;
  area_km2: number;
  generated_on: string;
  panels: { usable_fraction: number; module_watts: number; module_area_m2: number };
  solar: {
    weather_year: number;
    climate_years: string;
    tilt_degrees: number;
    azimuth_degrees: number;
    row_density: number;
    yield_kwh_per_kw: number;
    monthly_yield_kwh_per_kw: number[];
    low_year_factor: number;
  };
  sky: { year: number; scenes: number; cloud_frequency: number | null; ndvi: number | null } | null;
  totals: { buildings: number; without_height: number };
  footprint_sources: Record<string, number>;
  warnings: string[];
  buildings: RoofCollection;
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null;
}

/** Check the parts that the page depends on. The API checks the rest before it sends it. */
export function parseAnalysis(value: unknown): Analysis {
  const valid =
    isRecord(value) &&
    isRecord(value.bbox) &&
    isRecord(value.panels) &&
    isRecord(value.solar) &&
    Array.isArray(value.solar.monthly_yield_kwh_per_kw) &&
    isRecord(value.totals) &&
    Array.isArray(value.warnings) &&
    isRecord(value.buildings) &&
    Array.isArray(value.buildings.features) &&
    value.buildings.features.length > 0;
  if (!valid) throw new Error("The answer was not complete. Please try again.");
  return value as unknown as Analysis;
}

export interface Place {
  name: string;
  latitude: number;
  longitude: number;
}

async function readJson(response: Response): Promise<unknown> {
  try {
    return (await response.json()) as unknown;
  } catch {
    return null; // Not JSON, for example an error page of the host.
  }
}

async function get(url: string, signal?: AbortSignal): Promise<unknown> {
  const response = await fetch(url, { signal });
  const body = await readJson(response);
  if (!response.ok) {
    const reason = isRecord(body) && typeof body.error === "string" ? body.error : null;
    throw new Error(reason ?? "The server did not answer. Please try again.");
  }
  return body;
}

export async function fetchDemo(signal?: AbortSignal): Promise<Analysis> {
  return parseAnalysis(await get("/demo/kattankulathur.json", signal));
}

export async function fetchAnalysis(box: Box, signal?: AbortSignal): Promise<Analysis> {
  const query = new URLSearchParams(
    Object.entries(box).map(([side, degrees]) => [side, String(degrees)]),
  );
  return parseAnalysis(await get(`/api/analyze?${query}`, signal));
}

export async function fetchPlaces(text: string, signal?: AbortSignal): Promise<Place[]> {
  const body = await get(`/api/places?${new URLSearchParams({ q: text })}`, signal);
  return Array.isArray(body) ? (body as Place[]) : [];
}
