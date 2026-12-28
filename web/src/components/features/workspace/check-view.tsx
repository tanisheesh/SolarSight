"use client";

import { type ChangeEvent, useMemo, useState } from "react";
import type { ViewProps } from "@/components/features/workspace/views";
import { Block, ViewIntro } from "@/components/ui/block";
import { Button } from "@/components/ui/button";
import { DataTable } from "@/components/ui/data-table";
import { Facts } from "@/components/ui/facts";
import { INPUT } from "@/components/ui/field";
import { SaveButton } from "@/components/ui/save-button";
import { compare, type Comparison } from "@/lib/check";
import { roofLabel } from "@/lib/estimate";
import { csvFile, save } from "@/lib/files";
import { formatSigned, formatWhole } from "@/lib/format";

const TEMPLATE_ROWS = 3;

export function CheckView({ analysis, roofs }: ViewProps) {
  const [text, setText] = useState<string | null>(null);
  // The assumptions can change after the file was read, so the comparison is made again.
  const outcome = useMemo((): Comparison | string | null => {
    if (text === null) return null;
    try {
      return compare(text, analysis, roofs);
    } catch (error) {
      return error instanceof Error ? error.message : "The file could not be read.";
    }
  }, [text, analysis, roofs]);

  async function read(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    if (file) setText(await file.text());
  }

  const template = csvFile("measured-energy.csv", "Template", () => [
    ["id", "kwh_per_kw"],
    ...roofs.slice(0, TEMPLATE_ROWS).map((roof) => [roof.id, null]),
  ]);

  return (
    <div>
      <ViewIntro title="Check">
        Compare the estimates with the output of real systems, for example from an inverter or a
        meter. Your file stays in this browser and is not sent anywhere.
      </ViewIntro>
      <div className="grid gap-x-12 gap-y-8 lg:grid-cols-2">
        <Block title="Your measurements">
          <label className="block text-sm text-quiet">
            CSV file
            <input
              type="file"
              accept=".csv,text/csv"
              onChange={(event) => void read(event)}
              className={`mt-1 py-2 ${INPUT}`}
            />
          </label>
          {typeof outcome === "string" ? (
            <p role="alert" className="mt-3 border-l-2 border-red-600 pl-3 text-[15px]">
              {outcome}
            </p>
          ) : null}
        </Block>
        <Block title="What the file needs">
          <ul className="space-y-2 leading-7 text-quiet">
            <li>
              Which roof: a column <code>id</code>, or <code>latitude</code> and{" "}
              <code>longitude</code>.
            </li>
            <li>
              What it made in a year: <code>kwh_per_kw</code> for one kilowatt, or{" "}
              <code>annual_kwh</code> if the panels cover the whole usable roof.
            </li>
          </ul>
          <Button variant="secondary" className="mt-4" onClick={() => save(template)}>
            Download a template
          </Button>
        </Block>
      </div>
      {outcome && typeof outcome === "object" ? <Outcome result={outcome} /> : null}
    </div>
  );
}

function Outcome({ result }: { result: Comparison }) {
  const { pairs, unit, unmatched, correlation } = result;
  const share = (value: number) => formatSigned(value * 100);
  return (
    <div className="mt-10 grid gap-x-12 gap-y-10 lg:grid-cols-[22rem_1fr]">
      <Block title="Result">
        <Facts
          items={[
            { name: "Compared roofs", value: formatWhole(pairs.length) },
            { name: "Rows without a roof here", value: formatWhole(unmatched) },
            { name: "Mean difference", value: share(result.meanDifference) },
            {
              name: "Mean absolute difference",
              value: `${(result.meanAbsoluteDifference * 100).toFixed(1)}%`,
            },
            {
              name: "Root mean square error",
              value: `${formatWhole(result.rootMeanSquare)} ${unit}`,
            },
            {
              name: "Correlation (r)",
              value: correlation === null ? "needs 3 roofs" : correlation.toFixed(3),
            },
          ]}
        />
        <Scatter result={result} />
      </Block>
      <Block
        title="Roof by roof"
        action={
          <SaveButton
            file={csvFile("comparison.csv", "Measured and estimated", () => [
              ["Roof", "Building ID", `Measured (${unit})`, `Estimated (${unit})`, "Difference"],
              ...pairs.map(({ roof, measured, estimated }) => [
                roofLabel(roof),
                roof.id,
                measured,
                Math.round(estimated),
                Number((estimated / measured - 1).toFixed(4)),
              ]),
            ])}
          />
        }
      >
        <DataTable
          label="Measured and estimated energy"
          head={["Roof", "Measured", "Estimated", "Difference"]}
          rows={pairs.map(({ roof, measured, estimated }, index) => ({
            key: `${roof.id} ${index}`,
            cells: [
              roofLabel(roof),
              formatWhole(measured),
              formatWhole(estimated),
              share(estimated / measured - 1),
            ],
          }))}
        />
      </Block>
    </div>
  );
}

/** Points on the line are equal. The table next to it has the same numbers. */
function Scatter({ result: { pairs, unit } }: { result: Comparison }) {
  const top = Math.max(...pairs.flatMap(({ measured, estimated }) => [measured, estimated])) * 1.05;
  const at = (value: number) => (value / top) * 200;
  return (
    <figure className="mt-8">
      <svg viewBox="-2 -2 204 204" aria-hidden="true" className="w-full max-w-72">
        <path d="M0,0V200H200" className="fill-none stroke-line" />
        <path d="M0,200L200,0" className="fill-none stroke-quiet" strokeDasharray="4 4" />
        {pairs.map(({ roof, measured, estimated }, index) => (
          <circle
            key={`${roof.id} ${index}`}
            cx={at(measured)}
            cy={200 - at(estimated)}
            r="4"
            className="fill-accent stroke-page"
          />
        ))}
      </svg>
      <figcaption className="mt-2 text-sm text-quiet">
        Right: measured. Up: estimated. Both from 0 to {formatWhole(top)} {unit}. On the dashed line
        they are equal.
      </figcaption>
    </figure>
  );
}
