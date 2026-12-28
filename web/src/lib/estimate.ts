import type { Analysis, Roof } from "@/lib/analysis";

/** What a visitor can change. The defaults are those of src/solarsight/models.py. */
export interface Assumptions {
  usableFraction: number;
  moduleWatts: number;
  costPerKw: number;
  tariff: number;
  maintenance: number;
  degradation: number;
  lifetimeYears: number;
  co2KgPerKwh: number;
  /** The published score: weight of the sunlight, and where its classes start. */
  sunWeight: number;
  highFrom: number;
  mediumFrom: number;
}

export const DEFAULTS: Assumptions = {
  usableFraction: 0.7,
  moduleWatts: 350,
  costPerKw: 50_000,
  tariff: 8,
  maintenance: 0.01,
  degradation: 0.005,
  lifetimeYears: 25,
  co2KgPerKwh: 0.71,
  sunWeight: 0.7,
  highFrom: 0.7,
  mediumFrom: 0.4,
};

export const CLASSES = { high: "High", medium: "Medium", low: "Low" } as const;
export type ScoreClass = keyof typeof CLASSES;

export interface Money {
  cost: number;
  payback: number | null;
  lifetimeNet: number;
  co2Tonnes: number;
}

export interface Estimate extends Roof, Money {
  score_class: ScoreClass | null;
}

/** The same sum as src/solarsight/money.py. */
export function money(capacityKw: number, annualKwh: number, assumptions: Assumptions): Money {
  const balances = yearlyBalance(capacityKw, annualKwh, assumptions);
  let payback: number | null = null;
  for (let year = 0; year < assumptions.lifetimeYears && payback === null; year++) {
    const before = balances[year] ?? 0;
    const gain = (balances[year + 1] ?? 0) - before;
    if (gain > 0 && before + gain >= 0) payback = year + Math.max(-before, 0) / gain;
  }
  return {
    cost: capacityKw * assumptions.costPerKw,
    payback,
    lifetimeNet: balances.at(-1) ?? 0,
    co2Tonnes: (annualKwh * assumptions.co2KgPerKwh) / 1000,
  };
}

/** Money earned minus money spent, on the first day and after each year. */
export function yearlyBalance(
  capacityKw: number,
  annualKwh: number,
  { costPerKw, tariff, maintenance, degradation, lifetimeYears }: Assumptions,
): number[] {
  const cost = capacityKw * costPerKw;
  const balances = [-cost];
  let balance = -cost;
  for (let year = 0; year < lifetimeYears; year++) {
    balance += annualKwh * (1 - degradation) ** year * tariff - cost * maintenance;
    balances.push(balance);
  }
  return balances;
}

/** The score of the paper, like src/solarsight/scoring.py. A roof without cloud data has none. */
function scoreOf(roof: Roof, brightest: number, weight: number): number | null {
  if (roof.cloud_frequency === null || roof.paper_score === null) return null;
  if (weight === DEFAULTS.sunWeight) return roof.paper_score;
  const sunlight = (1 - (roof.shading_loss ?? 0)) / brightest;
  return weight * sunlight + (1 - weight) * (1 - roof.cloud_frequency);
}

function classOf(score: number | null, assumptions: Assumptions): ScoreClass | null {
  if (score === null) return null;
  if (score >= assumptions.highFrom) return "high";
  return score >= assumptions.mediumFrom ? "medium" : "low";
}

function estimate(
  roof: Roof,
  analysis: Analysis,
  assumptions: Assumptions,
  brightest: number,
): Estimate {
  const moduleArea = analysis.panels.module_area_m2;
  const usable = roof.roof_area_m2 * assumptions.usableFraction;
  // The area is rounded, so the panels of the server are exact and this can be one off.
  const panels =
    assumptions.usableFraction === analysis.panels.usable_fraction
      ? roof.panels
      : Math.floor((usable * analysis.solar.row_density) / moduleArea);
  const capacity = (panels * assumptions.moduleWatts) / 1000;
  const energy = capacity * roof.yield_kwh_per_kw;
  const score = scoreOf(roof, brightest, assumptions.sunWeight);
  return {
    ...roof,
    usable_area_m2: usable,
    panels,
    capacity_kw: capacity,
    annual_kwh: energy,
    paper_score: score,
    score_class: classOf(score, assumptions),
    ...money(capacity, energy, assumptions),
  };
}

export function estimateAll(analysis: Analysis, assumptions: Assumptions): Estimate[] {
  const roofs = analysis.buildings.features.map(({ properties }) => properties);
  const brightest = roofs.reduce((most, roof) => Math.max(most, 1 - (roof.shading_loss ?? 0)), 0);
  return roofs.map((roof) => estimate(roof, analysis, assumptions, brightest || 1));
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
  area: "Largest roof",
  score: "Highest published score",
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
    area: (a: Estimate, b: Estimate) => b.roof_area_m2 - a.roof_area_m2 || byEnergy(a, b),
    score: (a: Estimate, b: Estimate) =>
      (b.paper_score ?? -1) - (a.paper_score ?? -1) || byEnergy(a, b),
  }[sort];
  return [...roofs].sort(compare);
}

export function roofLabel(roof: Pick<Roof, "name" | "rank">): string {
  return roof.name || `Roof ${roof.rank}`;
}
