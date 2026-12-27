"use client";

import { useState } from "react";
import { formatEnergy } from "@/lib/format";

const MONTHS = [
  "January",
  "February",
  "March",
  "April",
  "May",
  "June",
  "July",
  "August",
  "September",
  "October",
  "November",
  "December",
] as const;

/** `yields` is the energy of one kilowatt per month. Every roof here has the same seasons. */
export function MonthChart({ yields, annualKwh }: { yields: number[]; annualKwh: number }) {
  const [active, setActive] = useState<number | null>(null);
  const total = yields.reduce((sum, value) => sum + value, 0);
  const energy = yields.map((value) => (value / total) * annualKwh);
  const highest = Math.max(...energy);
  const best = energy.indexOf(highest);
  const shown = active ?? best;

  return (
    <figure>
      <figcaption className="text-sm text-quiet">
        {active === null ? "Best month: " : null}
        {MONTHS[shown]},{" "}
        <span className="font-medium text-ink tabular-nums">
          {formatEnergy(energy[shown] ?? 0)}
        </span>
      </figcaption>
      <div
        aria-hidden="true"
        onMouseLeave={() => setActive(null)}
        className="mt-3 flex h-36 border-b border-line"
      >
        {energy.map((value, month) => (
          <div
            key={MONTHS[month]}
            onMouseEnter={() => setActive(month)}
            onClick={() => setActive(month)}
            className="flex flex-1 items-end px-px sm:px-0.5"
          >
            <div
              style={{ height: `${(value / highest) * 100}%` }}
              className={`w-full rounded-t bg-accent ${active === null || active === month ? "" : "opacity-50"}`}
            />
          </div>
        ))}
      </div>
      <div aria-hidden="true" className="mt-1 flex text-center text-xs text-quiet">
        {MONTHS.map((month) => (
          <span key={month} className="flex-1">
            {month[0]}
          </span>
        ))}
      </div>
      <table className="sr-only">
        <caption>Energy of all roofs per month</caption>
        <tbody>
          {energy.map((value, month) => (
            <tr key={MONTHS[month]}>
              <th scope="row">{MONTHS[month]}</th>
              <td>{formatEnergy(value)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </figure>
  );
}
