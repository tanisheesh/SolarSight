"use client";

import { useState } from "react";
import { FilterNote } from "@/components/features/workspace/filter-bar";
import type { ViewProps } from "@/components/features/workspace/views";
import { BarChart } from "@/components/ui/bar-chart";
import { Block, ViewIntro } from "@/components/ui/block";
import { DataTable } from "@/components/ui/data-table";
import { SaveButton } from "@/components/ui/save-button";
import { Select } from "@/components/ui/select";
import { CLASSES, type Estimate, roofLabel, type ScoreClass } from "@/lib/estimate";
import { csvFile, statisticRows } from "@/lib/files";
import { formatEnergy, formatPercent, formatWhole } from "@/lib/format";
import { type Measure, MEASURE_LABELS, type MeasureName, MEASURES } from "@/lib/measures";
import { MONTH_LETTERS, MONTHS } from "@/lib/months";
import { describe, histogram } from "@/lib/stats";

const TOP = 10;

export function ChartsView(props: ViewProps) {
  const { analysis, shown, totals } = props;
  const yields = analysis.solar.monthly_yield_kwh_per_kw;
  const total = yields.reduce((sum, value) => sum + value, 0);
  const best = shown.slice(0, TOP);

  return (
    <div>
      <ViewIntro title="Charts">
        How the roofs differ, and where the energy comes from. Hover over or tap a bar to read it.
      </ViewIntro>
      <FilterNote {...props} />
      {shown.length ? (
        <div className="grid gap-x-12 gap-y-12 lg:grid-cols-2">
          <Distribution roofs={shown} />
          <Statistics roofs={shown} />
          <Block title="Energy through the year">
            <BarChart
              caption="Energy of all shown roofs per month"
              names={MONTHS}
              ticks={MONTH_LETTERS}
              values={yields.map((value) => (value / total) * totals.annualKwh)}
              format={formatEnergy}
              highest="Best month"
            />
          </Block>
          <Block title={`The ${best.length} best roofs`}>
            <BarChart
              caption="Energy per year of the best roofs"
              names={best.map(roofLabel)}
              ticks={best.map((roof) => String(roof.rank))}
              values={best.map((roof) => roof.annual_kwh)}
              format={formatEnergy}
            />
            <p className="mt-2 text-sm text-quiet">
              They give{" "}
              {formatPercent(
                best.reduce((sum, roof) => sum + roof.annual_kwh, 0) / totals.annualKwh,
                0,
              )}{" "}
              of the energy of all shown roofs.
            </p>
          </Block>
          <Groups
            title="By class of the published score"
            roofs={shown}
            groupOf={(roof) => (roof.score_class ? CLASSES[roof.score_class] : "Unknown")}
            order={[
              ...(Object.keys(CLASSES) as ScoreClass[]).map((key) => CLASSES[key]),
              "Unknown",
            ]}
          />
          <Groups
            title="By source of the outline"
            roofs={shown}
            groupOf={(roof) => roof.source}
            order={Object.keys(analysis.footprint_sources)}
          />
        </div>
      ) : (
        <p className="text-quiet">No roof passes this filter.</p>
      )}
    </div>
  );
}

function Distribution({ roofs }: { roofs: readonly Estimate[] }) {
  const [name, setName] = useState<MeasureName>("area");
  const { read, format }: Measure = MEASURES[name];
  const bins = histogram(roofs.map(read));
  const every = Math.ceil(bins.length / 5);
  return (
    <Block
      title="How many roofs have which value"
      action={
        <SaveButton
          file={csvFile("distribution.csv", "Number of roofs per range", () => [
            [`${MEASURE_LABELS[name]}, from`, "to", "Roofs"],
            ...bins.map(({ from, to, count }) => [from, to, count]),
          ])}
        />
      }
    >
      <div className="mb-4">
        <Select label="Show" value={name} options={MEASURE_LABELS} onChange={setName} />
      </div>
      {bins.length ? (
        <BarChart
          key={name}
          caption={`Number of roofs by ${MEASURE_LABELS[name]}`}
          names={bins.map(({ from, to }) => `${format(from)} to ${format(to)}`)}
          ticks={bins.map(({ from }, index) => (index % every ? "" : format(from)))}
          values={bins.map(({ count }) => count)}
          format={(value) => `${formatWhole(value)} roofs`}
          highest="Most common"
        />
      ) : (
        <p className="text-quiet">There are no data for this.</p>
      )}
    </Block>
  );
}

function Statistics({ roofs }: { roofs: readonly Estimate[] }) {
  const names = Object.keys(MEASURES) as MeasureName[];
  return (
    <Block
      title="Statistics"
      action={
        <SaveButton
          file={csvFile("statistics.csv", "Statistics of every number", () => statisticRows(roofs))}
        />
      }
    >
      <DataTable
        label="Statistics of every number"
        head={["Number", "Lowest", "Median", "Mean", "Highest"]}
        rows={names.map((name) => {
          const { label, read, format }: Measure = MEASURES[name];
          const found = describe(roofs.map(read));
          const cells = found
            ? [found.min, found.median, found.mean, found.max].map((value) => format(value))
            : ["unknown", "", "", ""];
          return { key: name, cells: [label, ...cells] };
        })}
      />
    </Block>
  );
}

interface GroupsProps {
  title: string;
  roofs: readonly Estimate[];
  groupOf: (roof: Estimate) => string;
  order: readonly string[];
}

function Groups({ title, roofs, groupOf, order }: GroupsProps) {
  const all = roofs.reduce((sum, roof) => sum + roof.annual_kwh, 0);
  const groups = order
    .map((name) => ({ name, members: roofs.filter((roof) => groupOf(roof) === name) }))
    .filter(({ members }) => members.length);
  return (
    <Block title={title}>
      <DataTable
        label={title}
        head={["Group", "Roofs", "Energy per year", "Share"]}
        rows={groups.map(({ name, members }) => {
          const energy = members.reduce((sum, roof) => sum + roof.annual_kwh, 0);
          return {
            key: name,
            cells: [
              name,
              formatWhole(members.length),
              formatEnergy(energy),
              formatPercent(energy / all),
            ],
          };
        })}
      />
    </Block>
  );
}
