import type { LandAnalysis } from "@/lib/analysis";
import { type Assumptions, money, type Money } from "@/lib/estimate";

export interface LandPlan {
  /** Codes of the kinds of ground that panels may stand on. */
  codes: readonly number[];
  /** Panel area per ground area. The rest is for rows, paths and shade. */
  coverage: number;
}

/** Shrubs, grass and bare ground. Crops are a choice of the owner, so they start switched off. */
export const LAND_PLAN: LandPlan = { codes: [20, 30, 60], coverage: 0.35 };
/** Water, snow, wetland and buildings can never be chosen. */
export const POSSIBLE_GROUND: readonly number[] = [10, 20, 30, 40, 60, 100];

export interface LandEstimate extends Money {
  freeKm2: number;
  panels: number;
  capacityKw: number;
  annualKwh: number;
}

export function estimateLand(
  land: LandAnalysis,
  plan: LandPlan,
  assumptions: Assumptions,
): LandEstimate {
  const freeKm2 = land.cover
    .filter(({ code }) => plan.codes.includes(code))
    .reduce((sum, { gentle_km2 }) => sum + gentle_km2, 0);
  const panels = Math.floor((freeKm2 * 1e6 * plan.coverage) / land.panels.module_area_m2);
  const capacityKw = (panels * assumptions.moduleWatts) / 1000;
  const annualKwh = capacityKw * land.solar.yield_kwh_per_kw;
  return {
    freeKm2,
    panels,
    capacityKw,
    annualKwh,
    ...money(capacityKw, annualKwh, assumptions),
  };
}
