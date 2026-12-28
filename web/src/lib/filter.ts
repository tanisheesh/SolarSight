import { type Estimate, roofLabel, type ScoreClass } from "@/lib/estimate";

export interface Filter {
  text: string;
  source: string;
  scoreClass: ScoreClass | "all";
  minArea: number;
  /** 0 to 1. At 1, roofs with an unknown shade are shown too. */
  maxShade: number;
}

export const NO_FILTER: Filter = {
  text: "",
  source: "all",
  scoreClass: "all",
  minArea: 0,
  maxShade: 1,
};

export function isFiltered(filter: Filter): boolean {
  return (Object.keys(NO_FILTER) as (keyof Filter)[]).some((key) => filter[key] !== NO_FILTER[key]);
}

export function filterRoofs(roofs: readonly Estimate[], filter: Filter): Estimate[] {
  const text = filter.text.trim().toLowerCase();
  return roofs.filter(
    (roof) =>
      (!text || `${roofLabel(roof)} roof ${roof.rank} ${roof.id}`.toLowerCase().includes(text)) &&
      (filter.source === "all" || roof.source === filter.source) &&
      (filter.scoreClass === "all" || roof.score_class === filter.scoreClass) &&
      roof.roof_area_m2 >= filter.minArea &&
      (filter.maxShade >= 1 ||
        (roof.shading_loss !== null && roof.shading_loss <= filter.maxShade)),
  );
}
