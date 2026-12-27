import type { Feature, Polygon } from "geojson";
import type { Box } from "@/lib/analysis";

/** Side of the square that a visitor can analyse. 0.9 km gives 0.81 km², below the limit of 1. */
export const SIDE_KM = 0.9;
const KM_PER_DEGREE = 111.32;

/** Four digits are about 10 m. Equal areas then get equal addresses, which can be cached. */
function round(degrees: number): number {
  return Math.round(degrees * 1e4) / 1e4;
}

export function boxAround(longitude: number, latitude: number): Box {
  const dy = SIDE_KM / 2 / KM_PER_DEGREE;
  const dx = dy / Math.cos((latitude * Math.PI) / 180);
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
