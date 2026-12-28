"use client";

import { FilterNote } from "@/components/features/workspace/filter-bar";
import { Skyline } from "@/components/features/workspace/skyline";
import type { ViewProps } from "@/components/features/workspace/views";
import { BarChart } from "@/components/ui/bar-chart";
import { Block, ViewIntro } from "@/components/ui/block";
import { DataTable } from "@/components/ui/data-table";
import { Facts } from "@/components/ui/facts";
import { SaveButton } from "@/components/ui/save-button";
import { type Estimate, roofLabel } from "@/lib/estimate";
import { csvFile, shadeRows } from "@/lib/files";
import { formatEnergy, formatPercent, formatWhole } from "@/lib/format";
import { MONTH_LETTERS, MONTHS } from "@/lib/months";

const LISTED = 30;

export function ShadeView(props: ViewProps) {
  const { roofs, shown, selected, onSelect } = props;
  const shaded = shown
    .filter((roof) => roof.horizon.length)
    .sort((a, b) => (b.shading_loss ?? 0) - (a.shading_loss ?? 0));
  const roof = selected ?? shaded[0];

  return (
    <div>
      <ViewIntro title="Shade">
        Which buildings take light from a roof, in which direction they stand and in which months it
        matters. Only buildings count: trees and hills are not in the data.
      </ViewIntro>
      <FilterNote {...props} />
      <div className="grid gap-10 lg:grid-cols-[20rem_1fr]">
        <div className="min-w-0 max-lg:order-last">
          <Block
            title="Most shaded roofs"
            action={
              <SaveButton
                file={csvFile("shade.csv", "Which building shades which roof", () =>
                  shadeRows(shown),
                )}
              />
            }
          >
            {shaded.length ? (
              <ul className="divide-y divide-line border-y border-line lg:max-h-[36rem] lg:overflow-y-auto">
                {shaded.slice(0, LISTED).map((item) => (
                  <li key={item.id}>
                    <button
                      type="button"
                      aria-pressed={item.id === roof?.id}
                      onClick={() => onSelect(item.id)}
                      className={`flex min-h-11 w-full items-center justify-between gap-3 px-2 text-left text-[15px] hover:bg-panel ${item.id === roof?.id ? "bg-panel font-medium" : ""}`}
                    >
                      <span className="min-w-0 truncate">{roofLabel(item)}</span>
                      <span className="tabular-nums">{formatPercent(item.shading_loss ?? 0)}</span>
                    </button>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-quiet">None of these roofs loses light to another building.</p>
            )}
          </Block>
        </div>
        {roof ? <RoofShade key={roof.id} roof={roof} roofs={roofs} /> : null}
      </div>
    </div>
  );
}

function RoofShade({ roof, roofs }: { roof: Estimate; roofs: readonly Estimate[] }) {
  const loss = roof.shading_loss;
  const open = roof.annual_kwh / (1 - (loss ?? 0));
  const nameOf = ({ id, name }: Estimate["shaded_by"][number]) => {
    const neighbour = roofs.find((other) => other.id === id);
    return name || (neighbour ? roofLabel(neighbour) : "Building outside the area");
  };
  return (
    <div className="min-w-0 space-y-10">
      <Block title={roofLabel(roof)}>
        <div className="grid items-start gap-8 sm:grid-cols-2">
          <Facts
            items={[
              { name: "Lost to shade", value: loss === null ? "unknown" : formatPercent(loss) },
              { name: "Energy without shade", value: formatEnergy(open) },
              { name: "Energy with shade", value: formatEnergy(roof.annual_kwh) },
              { name: "Difference", value: formatEnergy(open - roof.annual_kwh) },
              {
                name: "Height of this building",
                value: roof.height_m === null ? "unknown" : `${roof.height_m.toFixed(1)} m`,
              },
            ]}
          />
          {roof.horizon.length ? <Skyline degrees={roof.horizon} /> : null}
        </div>
        {loss === null ? (
          <p className="mt-4 text-quiet">
            The height of this building is not known, so its shade cannot be worked out.
          </p>
        ) : null}
        {loss !== null && !roof.horizon.length ? (
          <p className="mt-4 text-quiet">Next to no light is lost on this roof.</p>
        ) : null}
      </Block>
      {roof.shading_by_month.length ? (
        <Block title="Lost in each month">
          <BarChart
            caption="Share of the energy that shade takes in each month"
            names={MONTHS}
            ticks={MONTH_LETTERS}
            values={roof.shading_by_month}
            format={formatPercent}
          />
        </Block>
      ) : null}
      {roof.shaded_by.length ? (
        <Block title="What stands in the light">
          <DataTable
            label="Buildings that shade this roof"
            head={["Building", "Height", "Higher by", "Share of the year"]}
            rows={roof.shaded_by.map((cause) => ({
              key: cause.id,
              cells: [
                nameOf(cause),
                `${cause.height_m.toFixed(1)} m`,
                `${formatWhole(cause.height_m - (roof.height_m ?? 0))} m`,
                formatPercent(cause.share),
              ],
            }))}
          />
          <p className="mt-2 text-sm text-quiet">
            The three that matter most, from 0.1% of the year.
          </p>
        </Block>
      ) : null}
    </div>
  );
}
