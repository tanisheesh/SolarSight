"use client";

import { useMemo, useState } from "react";
import { Block } from "@/components/ui/block";
import { DataTable } from "@/components/ui/data-table";
import { Facts } from "@/components/ui/facts";
import { Field } from "@/components/ui/field";
import { SaveButton } from "@/components/ui/save-button";
import { Select } from "@/components/ui/select";
import { type Estimate, roofLabel } from "@/lib/estimate";
import { csvFile } from "@/lib/files";
import { formatEnergy, formatPower, formatRupees, formatWhole } from "@/lib/format";
import { show } from "@/lib/measures";
import { PLAN_ORDERS, type PlanOrder, planRoofs } from "@/lib/plan";

const LISTED = 50;

interface BudgetPlannerProps {
  roofs: readonly Estimate[];
  onSelect: (id: string) => void;
}

export function BudgetPlanner({ roofs, onSelect }: BudgetPlannerProps) {
  const [budget, setBudget] = useState("10000000");
  const [pace, setPace] = useState("50");
  const [order, setOrder] = useState<PlanOrder>("payback");
  const steps = useMemo(
    () => planRoofs(roofs, Number(budget) || 0, Math.max(Number(pace) || 0, 1), order),
    [roofs, budget, pace, order],
  );
  const last = steps.at(-1);
  const sum = (read: (roof: Estimate) => number) =>
    steps.reduce((total, { roof }) => total + read(roof), 0);

  return (
    <Block
      title="Which roofs fit into my budget?"
      action={
        <SaveButton
          file={csvFile("plan.csv", "The roofs of the plan in their order", () => [
            ["Step", "Roof", "Building ID", "Capacity (kW)", "Cost (INR)", "Spent (INR)", "Month"],
            ...steps.map(({ roof, spent, month }, index) => [
              index + 1,
              roofLabel(roof),
              roof.id,
              Number(roof.capacity_kw.toFixed(2)),
              Math.round(roof.cost),
              Math.round(spent),
              month,
            ]),
          ])}
        />
      }
    >
      <div className="grid items-end gap-4 sm:grid-cols-3">
        <Field
          label="Budget in rupees"
          type="number"
          min={0}
          step={100_000}
          value={budget}
          onChange={(event) => setBudget(event.target.value)}
        />
        <Field
          label="Installed per month, in kW"
          type="number"
          min={1}
          step={10}
          value={pace}
          onChange={(event) => setPace(event.target.value)}
        />
        <Select stacked label="Order" value={order} options={PLAN_ORDERS} onChange={setOrder} />
      </div>
      {last ? (
        <div className="mt-6 grid gap-x-12 gap-y-8 lg:grid-cols-[20rem_1fr]">
          <Facts
            items={[
              { name: "Roofs", value: formatWhole(steps.length) },
              { name: "Cost", value: formatRupees(last.spent) },
              { name: "Panel capacity", value: formatPower(sum((roof) => roof.capacity_kw)) },
              { name: "Energy per year", value: formatEnergy(sum((roof) => roof.annual_kwh)) },
              { name: "Finished after", value: `${formatWhole(last.month)} months` },
            ]}
          />
          <div className="min-w-0">
            <DataTable
              label="Roofs of the plan"
              head={["Roof", "Capacity", "Cost", "Payback", "Spent so far", "Month"]}
              rows={steps.slice(0, LISTED).map(({ roof, spent, month }) => ({
                key: roof.id,
                cells: [
                  <button
                    key="name"
                    type="button"
                    onClick={() => onSelect(roof.id)}
                    className="min-h-8 text-left underline-offset-4 hover:underline"
                  >
                    {roofLabel(roof)}
                  </button>,
                  show(roof, "capacity"),
                  show(roof, "cost"),
                  show(roof, "payback"),
                  formatRupees(spent),
                  month,
                ],
              }))}
            />
            {steps.length > LISTED ? (
              <p className="mt-2 text-sm text-quiet">
                The first {LISTED} of {formatWhole(steps.length)}. The CSV has all of them.
              </p>
            ) : null}
          </div>
        </div>
      ) : (
        <p className="mt-6 text-quiet">No roof fits into this budget.</p>
      )}
    </Block>
  );
}
