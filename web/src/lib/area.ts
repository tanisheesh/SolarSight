import type { Feature, Polygon } from "geojson";
import type { Box } from "@/lib/analysis";

/** Size of the area to analyse. The API takes at most 1 km² of roofs and 100 km² of land. */
export interface Size {
  width: number;
  height: number;
}
export const ROOF_SIZE: Size = { width: 0.9, height: 0.9 };
export const LAND_SIZE: Size = { width: 2, height: 2 };
export const MAX_ROOF_KM2 = 1;
export const MAX_LAND_KM2 = 100;
const KM_PER_DEGREE = 111.32;

/** Four digits are about 10 m. Equal areas then get equal addresses, which can be cached. */
function round(degrees: number): number {
  return Math.round(degrees * 1e4) / 1e4;
}

export function boxAround(longitude: number, latitude: number, size: Size): Box {
  const dy = size.height / 2 / KM_PER_DEGREE;
  const dx = size.width / 2 / KM_PER_DEGREE / Math.cos((latitude * Math.PI) / 180);
  return {
    west: round(longitude - dx),
    south: round(latitude - dy),
    east: round(longitude + dx),
    north: round(latitude + dy),
  };
}

export function boxFeature({ west, south, east, north }: Box): Feature<Polygon> {
  const ring = [
    [west, south],
    [east, south],
    [east, north],
    [west, north],
    [west, south],
  ];
  return { type: "Feature", properties: {}, geometry: { type: "Polygon", coordinates: [ring] } };
}

export function centerOf({ west, south, east, north }: Box): [number, number] {
  return [(west + east) / 2, (south + north) / 2];
}

/** Distance on the ground. Good enough for the few kilometres of one area. */
export function metersBetween(first: readonly number[], second: readonly number[]): number {
  const [x1 = 0, y1 = 0] = first;
  const [x2 = 0, y2 = 0] = second;
  const east = (x2 - x1) * Math.cos((((y1 + y2) / 2) * Math.PI) / 180);
  return Math.hypot(east, y2 - y1) * KM_PER_DEGREE * 1000;
}
