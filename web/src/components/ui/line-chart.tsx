"use client";

import { type PointerEvent, useState } from "react";

interface Series {
  name: string;
  values: readonly (number | null)[];
}

interface LineChartProps {
  caption: string;
  names: readonly string[];
  /** Marks under the chart: index of the point and its text. */
  ticks: readonly (readonly [number, string])[];
  /** At most two. The second one is dashed and quiet, so colour alone never tells them apart. */
  series: readonly [Series] | readonly [Series, Series];
  format: (value: number) => string;
  /** Draw the line of zero, for values that change sign. */
  zero?: boolean;
}

const WIDTH = 600;
const HEIGHT = 170;
const EDGE = 8;
const STYLES = ["text-accent", "text-quiet"] as const;

/** Values over time that do not start at zero, such as temperatures. */
export function LineChart({ caption, names, ticks, series, format, zero }: LineChartProps) {
  const [active, setActive] = useState<number | null>(null);
  const numbers = series.flatMap(({ values }) => values.filter((value) => value !== null));
  const low = Math.min(...numbers, ...(zero ? [0] : []));
  const high = Math.max(...numbers, ...(zero ? [0] : []));
  const count = names.length;
  const shown = active ?? count - 1;
  const x = (index: number) => EDGE + (index / Math.max(count - 1, 1)) * (WIDTH - 2 * EDGE);
  const y = (value: number) =>
    HEIGHT - EDGE - ((value - low) / (high - low || 1)) * (HEIGHT - 2 * EDGE);
  const path = (values: Series["values"]) =>
    values
      .map((value, index) => {
        if (value === null) return "";
        const start = index === 0 || values[index - 1] === null;
        return `${start ? "M" : "L"}${x(index).toFixed(1)},${y(value).toFixed(1)}`;
      })
      .join("");
  const read = (value: number | null | undefined) =>
    value === null || value === undefined ? "no data" : format(value);

  function follow(event: PointerEvent<SVGSVGElement>) {
    const { left, width } = event.currentTarget.getBoundingClientRect();
    const share = ((event.clientX - left) / width) * WIDTH - EDGE;
    const index = Math.round((share / (WIDTH - 2 * EDGE)) * (count - 1));
    setActive(Math.min(Math.max(index, 0), count - 1));
  }

  return (
    <figure className="relative">
      <figcaption className="flex flex-wrap gap-x-4 text-sm text-quiet">
        <span>{names[shown]}</span>
        {series.map(({ name, values }, index) => (
          <span key={name} className="inline-flex items-center gap-1.5">
            <svg aria-hidden="true" width="18" height="6" className={STYLES[index]}>
              <Line d="M0,3L18,3" dashed={index === 1} />
            </svg>
            {name} <span className="font-medium text-ink tabular-nums">{read(values[shown])}</span>
          </span>
        ))}
      </figcaption>
      <div className="mt-3 grid grid-cols-[auto_1fr] gap-x-2 gap-y-1">
        <div
          aria-hidden="true"
          className="flex flex-col justify-between py-1 text-right text-xs whitespace-nowrap text-quiet tabular-nums"
        >
          <span>{format(high)}</span>
          <span>{format(low)}</span>
        </div>
        <svg
          aria-hidden="true"
          viewBox={`0 0 ${WIDTH} ${HEIGHT}`}
          preserveAspectRatio="none"
          onPointerMove={follow}
          onPointerDown={follow}
          onPointerLeave={() => setActive(null)}
          className="h-40 w-full min-w-0 touch-pan-y border-b border-line"
        >
          {zero ? (
            <g className="text-line">
              <Line d={`M0,${y(0)}L${WIDTH},${y(0)}`} />
            </g>
          ) : null}
          {active === null ? null : (
            <g className="text-line">
              <Line d={`M${x(active)},0L${x(active)},${HEIGHT}`} />
            </g>
          )}
          {series.map(({ name, values }, index) => (
            <g key={name} className={STYLES[index]}>
              <Line d={path(values)} dashed={index === 1} />
            </g>
          ))}
        </svg>
        <div
          aria-hidden="true"
          className="relative col-start-2 h-4 text-xs text-quiet tabular-nums"
        >
          {ticks.map(([index, text]) => (
            <span
              key={text + index}
              className={`absolute ${index === count - 1 && text.length > 1 ? "-translate-x-full" : "-translate-x-1/2"}`}
              style={{ left: `${(x(index) / WIDTH) * 100}%` }}
            >
              {text}
            </span>
          ))}
        </div>
      </div>
      {/* A table ignores the width of "sr-only", so a box around it has to hide it. */}
      <div className="sr-only">
        <table>
          <caption>{caption}</caption>
          <thead>
            <tr>
              <td />
              {series.map(({ name }) => (
                <th key={name} scope="col">
                  {name}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {names.map((name, index) => (
              <tr key={name}>
                <th scope="row">{name}</th>
                {series.map(({ name: label, values }) => (
                  <td key={label}>{read(values[index])}</td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </figure>
  );
}

function Line({ d, dashed = false }: { d: string; dashed?: boolean }) {
  return (
    <path
      d={d}
      fill="none"
      stroke="currentColor"
      strokeWidth={2}
      strokeDasharray={dashed ? "6 4" : undefined}
      strokeLinejoin="round"
      vectorEffect="non-scaling-stroke"
    />
  );
}
