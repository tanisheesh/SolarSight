import type { FeatureCollection, MultiPolygon, Polygon } from "geojson";

export interface Box {
  west: number;
  south: number;
  east: number;
  north: number;
}

/** A building that takes light from a roof, and its share of the yearly energy. */
export interface Cause {
  id: string;
  name: string;
  height_m: number;
  share: number;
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
  /** These three are empty when next to nothing is lost. */
  shading_by_month: number[];
  /** Height of the skyline in degrees, clockwise from north in steps of 10. */
  horizon: number[];
  shaded_by: Cause[];
}

export type RoofCollection = FeatureCollection<Polygon | MultiPolygon, Roof>;

export interface Solar {
  weather_year: number;
  climate_years: string;
  ghi_kwh_m2: number;
  plane_kwh_m2: number;
  tilt_degrees: number;
  azimuth_degrees: number;
  row_density: number;
  yield_kwh_per_kw: number;
  monthly_yield_kwh_per_kw: number[];
  low_year_factor: number;
}

export interface Climate {
  monthly_ghi_kwh_m2: number[];
  monthly_plane_kwh_m2: number[];
  monthly_temperature_c: number[];
  years: number[];
  yearly_ghi_kwh_m2: number[];
}

export interface Seasons {
  year: number;
  views: number[];
  cloudy_share: (number | null)[];
  surface_temperature_c: (number | null)[];
}

export interface Panels {
  usable_fraction: number;
  module_watts: number;
  module_area_m2: number;
  tilt_degrees: number | null;
}

/** What an analysis of roofs and one of open land have in common. */
interface Common {
  bbox: Box;
  area_km2: number;
  generated_on: string;
  panels: Panels;
  solar: Solar;
  climate: Climate;
  seasons: Seasons | null;
  warnings: string[];
}

export interface LandCover {
  code: number;
  name: string;
  area_km2: number;
  gentle_km2: number;
}

export interface LandAnalysis extends Common {
  cover: LandCover[];
}

export interface Analysis extends Common {
  sky: { year: number; scenes: number; cloud_frequency: number | null; ndvi: number | null } | null;
  totals: { buildings: number; without_height: number };
  footprint_sources: Record<string, number>;
  buildings: RoofCollection;
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null;
}

function isNumbers(value: unknown, length: number): boolean {
  return Array.isArray(value) && value.length === length && value.every(Number.isFinite);
}

const SOLAR_NUMBERS = [
  "weather_year",
  "ghi_kwh_m2",
  "plane_kwh_m2",
  "tilt_degrees",
  "azimuth_degrees",
  "row_density",
  "yield_kwh_per_kw",
  "low_year_factor",
] as const satisfies readonly (keyof Solar)[];

function isClimate(value: unknown): boolean {
  return (
    isRecord(value) &&
    isNumbers(value.monthly_ghi_kwh_m2, 12) &&
    isNumbers(value.monthly_plane_kwh_m2, 12) &&
    isNumbers(value.monthly_temperature_c, 12) &&
    Array.isArray(value.years) &&
    isNumbers(value.yearly_ghi_kwh_m2, value.years.length)
  );
}

function isSeasons(value: unknown): boolean {
  return (
    isRecord(value) &&
    ["views", "cloudy_share", "surface_temperature_c"].every((name) => {
      const months = value[name];
      return Array.isArray(months) && months.length === 12;
    })
  );
}

function hasCommonParts(value: unknown): value is Record<string, unknown> {
  return (
    isRecord(value) &&
    isRecord(value.bbox) &&
    ["west", "south", "east", "north"].every((side) =>
      Number.isFinite((value.bbox as Record<string, unknown>)[side]),
    ) &&
    isRecord(value.panels) &&
    Number.isFinite(value.panels.module_area_m2) &&
    isRecord(value.solar) &&
    SOLAR_NUMBERS.every((name) => Number.isFinite((value.solar as Solar)[name])) &&
    isNumbers(value.solar.monthly_yield_kwh_per_kw, 12) &&
    isClimate(value.climate) &&
    (value.seasons === null || isSeasons(value.seasons)) &&
    Array.isArray(value.warnings)
  );
}

function isRoof(feature: unknown): boolean {
  if (!isRecord(feature) || !isRecord(feature.properties) || !isRecord(feature.geometry)) {
    return false;
  }
  const { properties, geometry } = feature;
  return (
    ["rank", "panels", "roof_area_m2", "annual_kwh", "yield_kwh_per_kw"].every((name) =>
      Number.isFinite(properties[name]),
    ) &&
    ["id", "name", "source"].every((name) => typeof properties[name] === "string") &&
    ["shading_by_month", "horizon", "shaded_by"].every((name) => Array.isArray(properties[name])) &&
    (geometry.type === "Polygon" || geometry.type === "MultiPolygon") &&
    Array.isArray(geometry.coordinates)
  );
}

/** Check the parts that the page depends on. A file that a visitor opens comes here too. */
export function parseAnalysis(value: unknown): Analysis {
  const valid =
    hasCommonParts(value) &&
    isRecord(value.totals) &&
    isRecord(value.buildings) &&
    Array.isArray(value.buildings.features) &&
    value.buildings.features.length > 0 &&
    value.buildings.features.every(isRoof);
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

/** What a visitor asks for. Without a year or a tilt, the server chooses them. */
export interface AreaRequest {
  box: Box;
  year?: number;
  tilt?: number;
}

function toQuery({ box, year, tilt }: AreaRequest): URLSearchParams {
  const query = new URLSearchParams(
    Object.entries(box).map(([side, degrees]) => [side, String(degrees)]),
  );
  if (year !== undefined) query.set("year", String(year));
  if (tilt !== undefined) query.set("tilt", String(tilt));
  return query;
}

export async function fetchAnalysis(area: AreaRequest, signal?: AbortSignal): Promise<Analysis> {
  return parseAnalysis(await get(`/api/analyze?${toQuery(area)}`, signal));
}

export async function fetchLand(area: AreaRequest, signal?: AbortSignal): Promise<LandAnalysis> {
  const value = await get(`/api/land?${toQuery(area)}`, signal);
  if (!hasCommonParts(value) || !Array.isArray(value.cover)) {
    throw new Error("The answer was not complete. Please try again.");
  }
  return value as unknown as LandAnalysis;
}

export async function fetchPlaces(text: string, signal?: AbortSignal): Promise<Place[]> {
  const body = await get(`/api/places?${new URLSearchParams({ q: text })}`, signal);
  return Array.isArray(body) ? (body as Place[]) : [];
}
