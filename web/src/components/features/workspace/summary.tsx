import { Facts } from "@/components/ui/facts";
import type { Analysis } from "@/lib/analysis";
import type { Totals } from "@/lib/estimate";
import {
  formatEnergy,
  formatPercent,
  formatPower,
  formatRupees,
  formatWhole,
  formatYears,
} from "@/lib/format";

interface SummaryProps {
  analysis: Analysis;
  totals: Totals;
  /** Roofs without a known height, so without a known shade. */
  unknown: number;
}

export function Summary({ analysis, totals, unknown }: SummaryProps) {
  const dimYear = totals.annualKwh * analysis.solar.low_year_factor;
  return (
    <div>
      <p className="text-4xl font-semibold tracking-tight tabular-nums">
        {formatEnergy(totals.annualKwh)}
      </p>
      <p className="mt-1 text-quiet">
        a year from {formatWhole(totals.roofs)} roofs on {analysis.area_km2.toFixed(2)} km²
      </p>
      <div className="mt-4">
        <Facts
          items={[
            { name: "In a dim year (1 in 10)", value: formatEnergy(dimYear) },
            { name: "Panel capacity", value: formatPower(totals.capacityKw) },
            { name: "Lost to shade", value: formatPercent(totals.shadingLoss) },
            { name: "Cost", value: formatRupees(totals.cost) },
            { name: "Payback", value: formatYears(totals.payback) },
            { name: "CO₂ avoided", value: `${formatWhole(totals.co2Tonnes)} t a year` },
          ]}
        />
      </div>
      {unknown > 0 ? (
        <p className="mt-3 text-sm text-quiet">
          {formatWhole(unknown)} of these roofs have no height data, so no shade is counted for
          them.
        </p>
      ) : null}
      {analysis.warnings.map((warning) => (
        <p key={warning} className="mt-3 border-l-2 border-accent pl-3 text-sm">
          {warning}
        </p>
      ))}
    </div>
  );
}
