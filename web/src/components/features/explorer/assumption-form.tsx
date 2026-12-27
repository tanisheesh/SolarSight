import type { Assumptions } from "@/lib/estimate";
import { formatPercent, formatWhole } from "@/lib/format";

interface AssumptionFormProps {
  value: Assumptions;
  onChange: (value: Assumptions) => void;
}

const FIELDS: readonly {
  key: keyof Assumptions;
  label: string;
  min: number;
  max: number;
  step: number;
  show: (value: number) => string;
}[] = [
  {
    key: "usableFraction",
    label: "Usable part of each roof",
    min: 0.3,
    max: 1,
    step: 0.05,
    show: (value) => formatPercent(value, 0),
  },
  {
    key: "costPerKw",
    label: "Price per kW, installed",
    min: 30_000,
    max: 90_000,
    step: 1000,
    show: (value) => `₹${formatWhole(value)}`,
  },
  {
    key: "tariff",
    label: "Value of one kWh",
    min: 3,
    max: 15,
    step: 0.5,
    show: (value) => `₹${value.toFixed(2)}`,
  },
];

export function AssumptionForm({ value, onChange }: AssumptionFormProps) {
  return (
    <div className="grid gap-x-8 gap-y-4 sm:grid-cols-3">
      {FIELDS.map(({ key, label, min, max, step, show }) => (
        <div key={key} className="text-sm">
          <div className="flex justify-between gap-2">
            <label htmlFor={key} className="text-quiet">
              {label}
            </label>
            <span aria-hidden="true" className="font-medium tabular-nums">
              {show(value[key])}
            </span>
          </div>
          <input
            id={key}
            type="range"
            min={min}
            max={max}
            step={step}
            value={value[key]}
            aria-valuetext={show(value[key])}
            onChange={(event) => onChange({ ...value, [key]: Number(event.target.value) })}
            className="mt-1 h-11 w-full accent-accent"
          />
        </div>
      ))}
    </div>
  );
}
