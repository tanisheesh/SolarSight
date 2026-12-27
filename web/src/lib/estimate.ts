import type { Analysis, Roof } from "@/lib/analysis";

/** What a visitor can change. The defaults are those of src/solarsight/models.py. */
export interface Assumptions {
  usableFraction: number;
  costPerKw: number;
  tariff: number;
}

export const DEFAULTS: Assumptions = { usableFraction: 0.7, costPerKw: 50_000, tariff: 8 };

const MAINTENANCE = 0.01;
const DEGRADATION = 0.005;
const LIFETIME_YEARS = 25;
const CO2_KG_PER_KWH = 0.71;

export interface Money {
  cost: number;
  payback: number | null;
  lifetimeNet: number;
  co2Tonnes: number;
}

export interface Estimate extends Roof, Money {}

/** The same sum as src/solarsight/money.py. */
export function money(capacityKw: number, annualKwh: number, assumptions: Assumptions): Money {
  const cost = capacityKw * assumptions.costPerKw;
  let balance = -cost;
  let payback: number | null = null;
  for (let year = 0; year < LIFETIME_YEARS; year++) {
    const energy = annualKwh * (1 - DEGRADATION) ** year;
    const gain = energy * assumptions.tariff - cost * MAINTENANCE;
    if (payback === null && gain > 0 && balance + gain >= 0) {
      payback = year + Math.max(-balance, 0) / gain;
    }
    balance += gain;
  }
  return { cost, payback, lifetimeNet: balance, co2Tonnes: (annualKwh * CO2_KG_PER_KWH) / 1000 };
}

function estimate(roof: Roof, analysis: Analysis, assumptions: Assumptions): Estimate {
  const { module_area_m2: moduleArea, module_watts: watts } = analysis.panels;
  const usable = roof.roof_area_m2 * assumptions.usableFraction;
  // The area is rounded, so the panels of the server are exact and this can be one off.
  const panels =
    assumptions.usableFraction === analysis.panels.usable_fraction
      ? roof.panels
      : Math.floor((usable * analysis.solar.row_density) / moduleArea);
  const capacity = (panels * watts) / 1000;
  const energy = capacity * roof.yield_kwh_per_kw;
  return {
    ...roof,
    usable_area_m2: usable,
    panels,
    capacity_kw: capacity,
    annual_kwh: energy,
    ...money(capacity, energy, assumptions),
  };
}

export function estimateAll(analysis: Analysis, assumptions: Assumptions): Estimate[] {
  return analysis.buildings.features.map(({ properties }) =>
    estimate(properties, analysis, assumptions),
  );
}

export interface Totals extends Money {
  roofs: number;
  panels: number;
  capacityKw: number;
  annualKwh: number;
  shadingLoss: number;
}

export function sumUp(roofs: readonly Estimate[], assumptions: Assumptions): Totals {
  let panels = 0;
  let capacityKw = 0;
  let annualKwh = 0;
  let unshaded = 0;
  for (const roof of roofs) {
    panels += roof.panels;
    capacityKw += roof.capacity_kw;
    annualKwh += roof.annual_kwh;
    unshaded += roof.annual_kwh / (1 - (roof.shading_loss ?? 0));
  }
  return {
    roofs: roofs.length,
    panels,
    capacityKw,
    annualKwh,
    shadingLoss: unshaded > 0 ? 1 - annualKwh / unshaded : 0,
    ...money(capacityKw, annualKwh, assumptions),
  };
}

export const SORTS = {
  energy: "Most energy",
  payback: "Fastest payback",
  shade: "Least shade",
} as const;
export type Sort = keyof typeof SORTS;

export function sortRoofs(roofs: readonly Estimate[], sort: Sort): Estimate[] {
  const byEnergy = (a: Estimate, b: Estimate) => b.annual_kwh - a.annual_kwh || a.rank - b.rank;
  const compare = {
    energy: byEnergy,
    payback: (a: Estimate, b: Estimate) =>
      (a.payback ?? Infinity) === (b.payback ?? Infinity)
        ? byEnergy(a, b)
        : (a.payback ?? Infinity) - (b.payback ?? Infinity),
    shade: (a: Estimate, b: Estimate) =>
      (a.shading_loss ?? 1) - (b.shading_loss ?? 1) || byEnergy(a, b),
  }[sort];
  return [...roofs].sort(compare);
}

export function roofLabel(roof: Pick<Roof, "name" | "rank">): string {
  return roof.name || `Roof ${roof.rank}`;
}
