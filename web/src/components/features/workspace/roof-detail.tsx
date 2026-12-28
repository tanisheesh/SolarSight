import { X } from "lucide-react";
import { Facts } from "@/components/ui/facts";
import { type Estimate, roofLabel } from "@/lib/estimate";
import {
  formatEnergy,
  formatPercent,
  formatPower,
  formatRupees,
  formatWhole,
  formatYears,
} from "@/lib/format";
import { classLabel, show } from "@/lib/measures";

interface RoofDetailProps {
  roof: Estimate;
  count: number;
  lifetimeYears: number;
  onClose: () => void;
}

export function RoofDetail({ roof, count, lifetimeYears, onClose }: RoofDetailProps) {
  return (
    <div>
      <div className="flex items-start justify-between gap-3">
        <h2 className="text-xl font-semibold tracking-tight">{roofLabel(roof)}</h2>
        <button
          type="button"
          onClick={onClose}
          aria-label="Close and show the whole area"
          className="-mt-2 -mr-2 grid size-11 shrink-0 place-items-center rounded-md hover:bg-panel"
        >
          <X aria-hidden="true" size={20} />
        </button>
      </div>
      <p className="text-quiet">
        Number {formatWhole(roof.rank)} of {formatWhole(count)} by energy
      </p>
      <p className="mt-4 text-4xl font-semibold tracking-tight tabular-nums">
        {formatEnergy(roof.annual_kwh)}
      </p>
      <p className="mt-1 text-quiet">a year</p>
      <div className="mt-4">
        <Facts
          items={[
            { name: "Roof area", value: `${formatWhole(roof.roof_area_m2)} m²` },
            {
              name: "Panels",
              value: `${formatWhole(roof.panels)} (${formatPower(roof.capacity_kw)})`,
            },
            {
              name: "Lost to shade",
              value: roof.shading_loss === null ? "unknown" : formatPercent(roof.shading_loss),
            },
            {
              name: "Building height",
              value: roof.height_m === null ? "unknown" : `${roof.height_m.toFixed(0)} m`,
            },
            { name: "Cost", value: formatRupees(roof.cost) },
            { name: "Payback", value: formatYears(roof.payback) },
            { name: `Net gain in ${lifetimeYears} years`, value: formatRupees(roof.lifetimeNet) },
            { name: "Published score", value: `${show(roof, "score")} (${classLabel(roof)})` },
            { name: "Outline from", value: roof.source },
          ]}
        />
      </div>
      <p className="mt-3 flex gap-5 text-[15px] underline underline-offset-4">
        <a href="#shade" className="inline-flex min-h-11 items-center">
          Its shade
        </a>
        <a href="#budget" className="inline-flex min-h-11 items-center">
          Its budget
        </a>
      </p>
    </div>
  );
}
