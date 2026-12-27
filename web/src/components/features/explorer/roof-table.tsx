"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { type Estimate, roofLabel } from "@/lib/estimate";
import { formatPercent, formatWhole } from "@/lib/format";

const PAGE = 10;
const NUMBER = "px-3 py-2 text-right tabular-nums";

interface RoofTableProps {
  roofs: readonly Estimate[];
  selectedId: string | null;
  onSelect: (id: string) => void;
}

export function RoofTable({ roofs, selectedId, onSelect }: RoofTableProps) {
  const [shown, setShown] = useState(PAGE);
  const rows = roofs.slice(0, shown);
  return (
    <div>
      <div
        tabIndex={0}
        role="region"
        aria-label="Roofs, best first"
        className="overflow-x-auto border-y border-line"
      >
        <table className="w-full text-[15px]">
          <thead className="text-sm text-quiet">
            <tr className="border-b border-line">
              <th scope="col" className="py-2 pr-3 text-left font-medium">
                Roof
              </th>
              <th scope="col" className={`${NUMBER} font-medium`}>
                kWh a year
              </th>
              <th scope="col" className={`${NUMBER} font-medium`}>
                kW
              </th>
              <th scope="col" className={`${NUMBER} font-medium`}>
                Shade
              </th>
              <th scope="col" className={`${NUMBER} pr-0 font-medium`}>
                Payback
              </th>
            </tr>
          </thead>
          <tbody className="divide-y divide-line">
            {rows.map((roof) => (
              <tr key={roof.id} className={roof.id === selectedId ? "bg-panel" : undefined}>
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
                <td className={NUMBER}>{formatWhole(roof.annual_kwh)}</td>
                <td className={NUMBER}>{formatWhole(roof.capacity_kw)}</td>
                <td className={NUMBER}>
                  {roof.shading_loss === null ? "unknown" : formatPercent(roof.shading_loss)}
                </td>
                <td className={`${NUMBER} pr-0 whitespace-nowrap`}>
                  {roof.payback === null ? "never" : `${roof.payback.toFixed(1)} y`}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="mt-4 flex flex-wrap items-center gap-4">
        {shown < roofs.length ? (
          <Button variant="secondary" onClick={() => setShown(shown + 40)}>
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
