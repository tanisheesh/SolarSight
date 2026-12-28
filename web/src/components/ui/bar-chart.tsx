"use client";

import { useState } from "react";

interface BarChartProps {
  /** What a bar shows, for screen readers. */
  caption: string;
  /** Long names, shown when a bar is chosen. */
  names: readonly string[];
  /** Short marks under the bars. */
  ticks: readonly string[];
  values: readonly (number | null)[];
  format: (value: number) => string;
  /** Read out before the highest bar while none is chosen. */
  highest?: string;
}

/** One series of bars from zero. Hover or tap reads a bar out, and a hidden table has them all. */
export function BarChart({
  caption,
  names,
  ticks,
  values,
  format,
  highest = "Highest",
}: BarChartProps) {
  const [active, setActive] = useState<number | null>(null);
  const top = values.reduce<number>((most, value) => Math.max(most, value ?? 0), 0);
  const shown = active ?? values.indexOf(top);
  const read = (value: number | null | undefined) =>
    value === null || value === undefined ? "no data" : format(value);

  return (
    <figure className="relative">
      <figcaption className="text-sm text-quiet">
        {active === null ? `${highest}: ` : null}
        {names[shown]},{" "}
        <span className="font-medium text-ink tabular-nums">{read(values[shown])}</span>
      </figcaption>
      <div
        aria-hidden="true"
        onMouseLeave={() => setActive(null)}
        className="mt-3 flex h-36 border-b border-line"
      >
        {values.map((value, index) => (
          <div
            key={names[index]}
            onMouseEnter={() => setActive(index)}
            onClick={() => setActive(index)}
            className="flex min-w-0 flex-1 items-end justify-center px-px"
          >
            <div
              style={{ height: `${top > 0 ? ((value ?? 0) / top) * 100 : 0}%` }}
              className={`w-full max-w-8 rounded-t bg-accent ${active === null || active === index ? "" : "opacity-50"}`}
            />
          </div>
        ))}
      </div>
      <div aria-hidden="true" className="mt-1 flex text-center text-xs text-quiet tabular-nums">
        {ticks.map((tick, index) => (
          <span key={names[index]} className="min-w-0 flex-1 whitespace-nowrap">
            {tick}
          </span>
        ))}
      </div>
      {/* A table ignores the width of "sr-only", so a box around it has to hide it. */}
      <div className="sr-only">
        <table>
          <caption>{caption}</caption>
          <tbody>
            {values.map((value, index) => (
              <tr key={names[index]}>
                <th scope="row">{names[index]}</th>
                <td>{read(value)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </figure>
  );
}
