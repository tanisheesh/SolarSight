import { RoofPlan } from "@/components/features/workspace/roof-plan";
import type { ViewProps } from "@/components/features/workspace/views";
import { BarChart } from "@/components/ui/bar-chart";
import { Block } from "@/components/ui/block";
import { DataTable } from "@/components/ui/data-table";
import { roofLabel } from "@/lib/estimate";
import { summaryRows } from "@/lib/files";
import { formatEnergy, formatWhole } from "@/lib/format";
import { type MeasureName, show } from "@/lib/measures";
import { MONTH_LETTERS, MONTHS } from "@/lib/months";
import { SITE_URL } from "@/lib/site";

export const SECTIONS = {
  map: "Map",
  numbers: "Numbers",
  roofs: "Best roofs",
  months: "Months",
} as const;
export type SectionName = keyof typeof SECTIONS;

const COLUMNS: readonly [string, MeasureName][] = [
  ["Energy", "energy"],
  ["Capacity", "capacity"],
  ["Roof area", "area"],
  ["Shade", "shade"],
  ["Cost", "cost"],
  ["Payback", "payback"],
];

interface ReportProps extends ViewProps {
  rows: number;
  sections: readonly SectionName[];
}

/** What is printed. On the screen it is a preview. */
export function Report(props: ReportProps) {
  const { analysis, title, roofs, shown, totals, assumptions, rows, sections } = props;
  const yields = analysis.solar.monthly_yield_kwh_per_kw;
  const total = yields.reduce((sum, value) => sum + value, 0);
  const facts = summaryRows(analysis, shown, assumptions).slice(1);
  return (
    <article
      aria-label="Report"
      className="mt-8 space-y-10 rounded-md border border-line p-5 sm:p-10 print:mt-0 print:border-0 print:p-0"
    >
      <header>
        <h2 className="text-3xl font-semibold tracking-tight">{title}</h2>
        <p className="mt-2 max-w-3xl leading-7 text-quiet">
          Solar energy of {formatWhole(shown.length)} roofs: an estimate of{" "}
          <span className="font-medium text-ink">{formatEnergy(totals.annualKwh)}</span> in a
          typical year. Made with SolarSight ({SITE_URL.replace("https://", "")}) on{" "}
          {analysis.generated_on}.
        </p>
        <div className="mt-4 text-sm leading-6 text-quiet">
          <p>
            These are estimates from a model and not measurements. Trees, water tanks and the
            condition of a roof are not in the data, so a site visit has to follow.
          </p>
          <p>
            Roofs: OpenStreetMap (ODbL) and Google Open Buildings (CC BY 4.0). Sunlight: NASA POWER.
            Clouds: Copernicus Sentinel-2.
          </p>
        </div>
      </header>
      {sections.includes("map") ? (
        <Block title="Map">
          <RoofPlan analysis={analysis} roofs={roofs} shown={shown} />
        </Block>
      ) : null}
      {sections.includes("numbers") ? (
        <Block title="Numbers">
          <dl className="gap-x-12 text-[15px] sm:columns-2 print:columns-2">
            {facts.map(([name, value]) => (
              <div
                key={name}
                className="flex break-inside-avoid items-baseline justify-between gap-4 border-b border-line py-1.5"
              >
                <dt className="text-quiet">{name}</dt>
                <dd className="text-right font-medium tabular-nums">
                  {typeof value === "number" && Math.abs(value) >= 1000
                    ? formatWhole(value)
                    : value}
                </dd>
              </div>
            ))}
          </dl>
        </Block>
      ) : null}
      {sections.includes("months") ? (
        <Block title="Energy through the year">
          <BarChart
            caption="Energy of the roofs of this report per month"
            names={MONTHS}
            ticks={MONTH_LETTERS}
            values={yields.map((value) => (value / total) * totals.annualKwh)}
            format={formatEnergy}
            highest="Best month"
          />
        </Block>
      ) : null}
      {sections.includes("roofs") ? (
        <Block title="Best roofs">
          <DataTable
            label="Best roofs of the report"
            head={["Roof", ...COLUMNS.map(([label]) => label)]}
            rows={shown.slice(0, rows).map((roof) => ({
              key: roof.id,
              cells: [roofLabel(roof), ...COLUMNS.map(([, name]) => show(roof, name))],
            }))}
          />
        </Block>
      ) : null}
    </article>
  );
}
