"use client";

import { useMemo, useState } from "react";
import { AssumptionForm } from "@/components/features/workspace/assumption-form";
import { FilterBar, FilterNote } from "@/components/features/workspace/filter-bar";
import { RoofDetail } from "@/components/features/workspace/roof-detail";
import { MAX_COMPARED, RoofTable } from "@/components/features/workspace/roof-table";
import type { ViewProps } from "@/components/features/workspace/views";
import { Block, ViewIntro } from "@/components/ui/block";
import { DataTable } from "@/components/ui/data-table";
import { SaveButton } from "@/components/ui/save-button";
import { Select } from "@/components/ui/select";
import { type Estimate, roofLabel, type Sort, SORTS, sortRoofs } from "@/lib/estimate";
import { roofRows } from "@/lib/export";
import { csvFile } from "@/lib/files";
import { classLabel, MEASURE_LABELS, type MeasureName, show } from "@/lib/measures";

export function RoofsView(props: ViewProps) {
  const { roofs, shown, selected, onSelect } = props;
  const [sort, setSort] = useState<Sort>("energy");
  const [compared, setCompared] = useState<readonly string[]>([]);
  const sorted = useMemo(() => sortRoofs(shown, sort), [shown, sort]);
  const chosen = compared.flatMap((id) => roofs.find((roof) => roof.id === id) ?? []);

  function toggle(id: string) {
    setCompared((ids) => (ids.includes(id) ? ids.filter((other) => other !== id) : [...ids, id]));
  }

  return (
    <div>
      <ViewIntro title="Roofs">
        Search, filter and sort all roofs. Tick up to {MAX_COMPARED} of them to see them side by
        side. The filter also counts for the map, the charts, the budget and the report.
      </ViewIntro>
      <FilterBar {...props} />
      <div className="mt-6 mb-3 flex flex-wrap items-center justify-between gap-3">
        <Select label="Order" value={sort} options={SORTS} onChange={setSort} />
        <SaveButton
          file={csvFile("roof-list.csv", "The roofs of this list", () => roofRows(sorted))}
        />
      </div>
      <FilterNote {...props} />
      {chosen.length ? <Comparison roofs={chosen} /> : null}
      <div className={selected ? "grid gap-8 xl:grid-cols-[1fr_20rem]" : undefined}>
        {selected ? (
          <aside className="xl:order-last" aria-label="Chosen roof">
            <RoofDetail
              roof={selected}
              count={roofs.length}
              lifetimeYears={props.assumptions.lifetimeYears}
              onClose={() => onSelect(null)}
            />
          </aside>
        ) : null}
        <div className="min-w-0">
          <RoofTable
            roofs={sorted}
            selectedId={selected?.id ?? null}
            onSelect={onSelect}
            compared={compared}
            onCompare={toggle}
          />
        </div>
      </div>
      <div className="mt-12">
        <Block title="Published score">
          <p className="mb-4 max-w-3xl leading-7 text-quiet">
            The paper scores each roof by its sunlight and by how rarely clouds cover it. Change the
            weights and the limits of the classes here. The ranking by energy does not use them.
          </p>
          <AssumptionForm
            fields={["sunWeight", "highFrom", "mediumFrom"]}
            value={props.assumptions}
            onChange={props.onAssumptions}
          />
        </Block>
      </div>
    </div>
  );
}

function Comparison({ roofs }: { roofs: readonly Estimate[] }) {
  const names = Object.keys(MEASURE_LABELS) as MeasureName[];
  return (
    <div className="mb-10">
      <Block title="Side by side">
        <DataTable
          label="Chosen roofs side by side"
          head={["", ...roofs.map(roofLabel)]}
          rows={[
            ...names.map((name) => ({
              key: name,
              cells: [MEASURE_LABELS[name], ...roofs.map((roof) => show(roof, name))],
            })),
            { key: "class", cells: ["Class of the score", ...roofs.map(classLabel)] },
            { key: "source", cells: ["Outline from", ...roofs.map((roof) => roof.source)] },
          ]}
        />
      </Block>
    </div>
  );
}
