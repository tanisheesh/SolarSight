"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { type Estimate, roofLabel } from "@/lib/estimate";
import { formatWhole } from "@/lib/format";
import { classLabel, type MeasureName, show } from "@/lib/measures";

const PAGE = 25;
export const MAX_COMPARED = 4;
const COLUMNS: readonly [string, MeasureName][] = [
  ["Energy", "energy"],
  ["Capacity", "capacity"],
  ["Roof area", "area"],
  ["Shade", "shade"],
  ["Height", "height"],
  ["Clouds", "clouds"],
  ["Score", "score"],
  ["Cost", "cost"],
  ["Payback", "payback"],
];
const NUMBER = "px-3 py-2 text-right whitespace-nowrap tabular-nums";

interface RoofTableProps {
  roofs: readonly Estimate[];
  selectedId: string | null;
  onSelect: (id: string) => void;
  compared: readonly string[];
  onCompare: (id: string) => void;
}

export function RoofTable({ roofs, selectedId, onSelect, compared, onCompare }: RoofTableProps) {
  const [limit, setLimit] = useState(PAGE);
  const rows = roofs.slice(0, limit);
  if (!roofs.length) return <p className="py-6 text-quiet">No roof passes this filter.</p>;
  return (
    <div>
      <div
        tabIndex={0}
        role="region"
        aria-label="Roofs"
        className="overflow-x-auto border-y border-line"
      >
        <table className="w-full text-[15px]">
          <thead className="text-sm text-quiet">
            <tr className="border-b border-line">
              <th scope="col" className="py-2 pr-3 text-left font-medium">
                Compare
              </th>
              <th scope="col" className="py-2 pr-3 text-left font-medium">
                Roof
              </th>
              {COLUMNS.map(([label]) => (
                <th key={label} scope="col" className={`${NUMBER} font-medium`}>
                  {label}
                </th>
              ))}
              <th scope="col" className={`${NUMBER} pr-0 font-medium`}>
                Class
              </th>
            </tr>
          </thead>
          <tbody className="divide-y divide-line">
            {rows.map((roof) => {
              const chosen = compared.includes(roof.id);
              return (
                <tr key={roof.id} className={roof.id === selectedId ? "bg-panel" : undefined}>
                  <td>
                    <label className="grid size-11 cursor-pointer place-items-center">
                      <span className="sr-only">Compare {roofLabel(roof)}</span>
                      <input
                        type="checkbox"
                        checked={chosen}
                        disabled={!chosen && compared.length >= MAX_COMPARED}
                        onChange={() => onCompare(roof.id)}
                        className="size-4 accent-accent"
                      />
                    </label>
                  </td>
                  <th scope="row" className="min-w-40 text-left font-normal">
                    <button
                      type="button"
                      aria-pressed={roof.id === selectedId}
                      onClick={() => onSelect(roof.id)}
                      className="min-h-11 w-full py-1 pr-3 text-left underline-offset-4 hover:underline"
                    >
                      {roofLabel(roof)}
                    </button>
                  </th>
                  {COLUMNS.map(([label, name]) => (
                    <td key={label} className={NUMBER}>
                      {show(roof, name)}
                    </td>
                  ))}
                  <td className={`${NUMBER} pr-0`}>{classLabel(roof)}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      <div className="mt-4 flex flex-wrap items-center gap-4">
        {limit < roofs.length ? (
          <Button variant="secondary" onClick={() => setLimit(limit + 100)}>
            Show more
          </Button>
        ) : null}
        <p className="text-sm text-quiet">
          {formatWhole(rows.length)} of {formatWhole(roofs.length)} roofs
        </p>
      </div>
    </div>
  );
}
