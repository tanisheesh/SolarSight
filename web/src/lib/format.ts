const WHOLE = new Intl.NumberFormat("en-IN", { maximumFractionDigits: 0 });

export function formatWhole(value: number): string {
  return WHOLE.format(value);
}

/** Energy in the unit that keeps the number short. */
export function formatEnergy(kwh: number): string {
  if (kwh >= 1e6) return `${(kwh / 1e6).toFixed(2)} GWh`;
  if (kwh >= 1e4) return `${(kwh / 1e3).toFixed(0)} MWh`;
  return `${formatWhole(kwh)} kWh`;
}

export function formatPower(kw: number): string {
  return kw >= 1000 ? `${(kw / 1000).toFixed(1)} MW` : `${kw.toFixed(kw < 100 ? 1 : 0)} kW`;
}

/** Rupees in lakh and crore, as they are read in India. */
export function formatRupees(value: number): string {
  if (value < 0) return `−${formatRupees(-value)}`;
  if (value >= 1e7) return `₹${(value / 1e7).toFixed(2)} crore`;
  if (value >= 1e5) return `₹${(value / 1e5).toFixed(2)} lakh`;
  return `₹${formatWhole(value)}`;
}

export function formatPercent(share: number, digits = 1): string {
  return `${(share * 100).toFixed(digits)}%`;
}

export function formatSigned(percent: number): string {
  return `${percent > 0 ? "+" : ""}${percent.toFixed(1)}%`;
}

export function formatYears(years: number | null): string {
  return years === null ? "never" : `${years.toFixed(1)} years`;
}
