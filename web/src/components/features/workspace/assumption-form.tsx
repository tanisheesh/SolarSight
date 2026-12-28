import { Slider } from "@/components/ui/slider";
import { type Assumptions, DEFAULTS } from "@/lib/estimate";
import { formatPercent, formatWhole } from "@/lib/format";

interface FieldRange {
  label: string;
  min: number;
  max: number;
  step: number;
  show: (value: number) => string;
}

const share = (value: number) => formatPercent(value, 0);
const RANGES: Record<keyof Assumptions, FieldRange> = {
  usableFraction: { label: "Usable part of each roof", min: 0.3, max: 1, step: 0.05, show: share },
  moduleWatts: {
    label: "Power of one panel (1.7 m²)",
    min: 250,
    max: 420,
    step: 10,
    show: (value) => `${value} W`,
  },
  costPerKw: {
    label: "Price per kW, installed",
    min: 30_000,
    max: 90_000,
    step: 1000,
    show: (value) => `₹${formatWhole(value)}`,
  },
  tariff: {
    label: "Value of one kWh",
    min: 3,
    max: 15,
    step: 0.5,
    show: (value) => `₹${value.toFixed(2)}`,
  },
  maintenance: {
    label: "Upkeep per year, of the price",
    min: 0,
    max: 0.05,
    step: 0.005,
    show: formatPercent,
  },
  degradation: {
    label: "Panels get weaker per year",
    min: 0,
    max: 0.02,
    step: 0.001,
    show: formatPercent,
  },
  lifetimeYears: {
    label: "Lifetime",
    min: 10,
    max: 35,
    step: 1,
    show: (value) => `${value} years`,
  },
  co2KgPerKwh: {
    label: "CO₂ of one kWh from the grid",
    min: 0,
    max: 1.2,
    step: 0.01,
    show: (value) => `${value.toFixed(2)} kg`,
  },
  sunWeight: { label: "Weight of the sunlight", min: 0, max: 1, step: 0.05, show: share },
  highFrom: {
    label: "“High” starts at",
    min: 0.5,
    max: 0.95,
    step: 0.01,
    show: (value) => value.toFixed(2),
  },
  mediumFrom: {
    label: "“Medium” starts at",
    min: 0.1,
    max: 0.9,
    step: 0.01,
    show: (value) => value.toFixed(2),
  },
};

interface AssumptionFormProps {
  fields: readonly (keyof Assumptions)[];
  value: Assumptions;
  onChange: (value: Assumptions) => void;
}

/** Sliders for some of the assumptions. All views share the values. */
export function AssumptionForm({ fields, value, onChange }: AssumptionFormProps) {
  const changed = fields.some((name) => value[name] !== DEFAULTS[name]);

  function reset() {
    onChange({ ...value, ...Object.fromEntries(fields.map((name) => [name, DEFAULTS[name]])) });
  }

  return (
    <div>
      <div className="grid gap-x-10 gap-y-2 sm:grid-cols-2 lg:grid-cols-3">
        {fields.map((name) => (
          <Slider
            key={name}
            {...RANGES[name]}
            value={value[name]}
            onChange={(next) => onChange({ ...value, [name]: next })}
          />
        ))}
      </div>
      {changed ? (
        <button
          type="button"
          onClick={reset}
          className="min-h-11 text-sm text-quiet underline underline-offset-4 hover:text-ink"
        >
          Back to the defaults
        </button>
      ) : null}
    </div>
  );
}
