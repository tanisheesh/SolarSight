"use client";

import { useState } from "react";
import { AssumptionForm } from "@/components/features/workspace/assumption-form";
import { BudgetPlanner } from "@/components/features/workspace/budget-planner";
import { FilterNote } from "@/components/features/workspace/filter-bar";
import type { ViewProps } from "@/components/features/workspace/views";
import { Block, ViewIntro } from "@/components/ui/block";
import { Facts } from "@/components/ui/facts";
import { LineChart } from "@/components/ui/line-chart";
import { SaveButton } from "@/components/ui/save-button";
import { Select } from "@/components/ui/select";
import { type Assumptions, money, roofLabel, yearlyBalance } from "@/lib/estimate";
import { csvFile } from "@/lib/files";
import { formatEnergy, formatPower, formatRupees, formatWhole, formatYears } from "@/lib/format";

const FIELDS: readonly (keyof Assumptions)[] = [
  "costPerKw",
  "tariff",
  "maintenance",
  "degradation",
  "lifetimeYears",
  "co2KgPerKwh",
];

export function BudgetView(props: ViewProps) {
  const { shown, totals, selected, assumptions } = props;
  const [scope, setScope] = useState<"all" | "roof">(selected ? "roof" : "all");
  const roof = scope === "roof" ? selected : null;
  const capacity = roof?.capacity_kw ?? totals.capacityKw;
  const energy = roof?.annual_kwh ?? totals.annualKwh;
  const result = money(capacity, energy, assumptions);
  const balances = yearlyBalance(capacity, energy, assumptions);
  const years = balances.map((_, year) => (year ? `After year ${year}` : "At the start"));

  return (
    <div>
      <ViewIntro title="Budget">
        What the panels cost and earn, and which roofs fit into a budget. Subsidies, loans and taxes
        are not included.
      </ViewIntro>
      <FilterNote {...props} />
      <AssumptionForm fields={FIELDS} value={assumptions} onChange={props.onAssumptions} />
      <div className="mt-10 grid gap-x-12 gap-y-10 lg:grid-cols-2">
        <Block title="Cost and gain">
          <div className="mb-3">
            <Select<string>
              label="For"
              value={roof ? "roof" : "all"}
              options={{
                all: `All ${formatWhole(shown.length)} shown roofs`,
                ...(selected && { roof: roofLabel(selected) }),
              }}
              onChange={(next) => setScope(next === "roof" ? "roof" : "all")}
            />
          </div>
          {selected ? null : (
            <p className="mb-3 text-sm text-quiet">
              Choose a roof on the map or in the list to see it here alone.
            </p>
          )}
          <Facts
            items={[
              { name: "Panel capacity", value: formatPower(capacity) },
              { name: "Energy per year", value: formatEnergy(energy) },
              { name: "Cost", value: formatRupees(result.cost) },
              {
                name: "Gain in the first year",
                value: formatRupees((balances[1] ?? 0) - (balances[0] ?? 0)),
              },
              { name: "Payback", value: formatYears(result.payback) },
              {
                name: `Net gain in ${assumptions.lifetimeYears} years`,
                value: formatRupees(result.lifetimeNet),
              },
              { name: "CO₂ avoided", value: `${formatWhole(result.co2Tonnes)} t a year` },
            ]}
          />
        </Block>
        <Block
          title="Balance over the years"
          action={
            <SaveButton
              file={csvFile("balance.csv", "Balance per year", () => [
                ["Year", "Balance (INR)"],
                ...balances.map((value, year) => [year, Math.round(value)]),
              ])}
            />
          }
        >
          <LineChart
            zero
            caption="Money earned minus money spent"
            names={years}
            ticks={balances.flatMap((_, year) => (year % 5 ? [] : [[year, String(year)] as const]))}
            series={[{ name: "Balance", values: balances }]}
            format={formatRupees}
          />
        </Block>
      </div>
      <div className="mt-12">
        <BudgetPlanner roofs={shown} onSelect={props.onSelect} />
      </div>
    </div>
  );
}
