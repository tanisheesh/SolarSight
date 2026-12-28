import type { Estimate } from "@/lib/estimate";

export const PLAN_ORDERS = {
  payback: "Fastest payback first",
  energy: "Most energy first",
  small: "Lowest cost first",
} as const;
export type PlanOrder = keyof typeof PLAN_ORDERS;

export interface Step {
  roof: Estimate;
  /** Money and months after this roof is done. */
  spent: number;
  month: number;
}

/** Fill the budget roof by roof. One that no longer fits is skipped, so a smaller one can follow. */
export function planRoofs(
  roofs: readonly Estimate[],
  budget: number,
  kwPerMonth: number,
  order: PlanOrder,
): Step[] {
  const compare = {
    payback: (a: Estimate, b: Estimate) => (a.payback ?? Infinity) - (b.payback ?? Infinity),
    energy: () => 0,
    small: (a: Estimate, b: Estimate) => a.cost - b.cost,
  }[order];
  const sorted = roofs
    .filter((roof) => roof.capacity_kw > 0)
    .sort((a, b) => compare(a, b) || b.annual_kwh - a.annual_kwh);
  const steps: Step[] = [];
  let spent = 0;
  let capacity = 0;
  for (const roof of sorted) {
    if (spent + roof.cost > budget) continue;
    spent += roof.cost;
    capacity += roof.capacity_kw;
    steps.push({ roof, spent, month: Math.ceil(capacity / kwPerMonth) });
  }
  return steps;
}
