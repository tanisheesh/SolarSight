export interface Summary {
  count: number;
  missing: number;
  min: number;
  lowerQuarter: number;
  median: number;
  mean: number;
  upperQuarter: number;
  max: number;
  deviation: number;
}

function quantile(sorted: readonly number[], share: number): number {
  const position = (sorted.length - 1) * share;
  const low = sorted[Math.floor(position)] ?? 0;
  const high = sorted[Math.ceil(position)] ?? low;
  return low + (high - low) * (position - Math.floor(position));
}

export function known(values: readonly (number | null)[]): number[] {
  return values.filter((value) => value !== null);
}

export function describe(values: readonly (number | null)[]): Summary | null {
  const sorted = known(values).sort((a, b) => a - b);
  if (!sorted.length) return null;
  const mean = sorted.reduce((sum, value) => sum + value, 0) / sorted.length;
  const squares = sorted.reduce((sum, value) => sum + (value - mean) ** 2, 0);
  return {
    count: sorted.length,
    missing: values.length - sorted.length,
    min: sorted[0] ?? 0,
    lowerQuarter: quantile(sorted, 0.25),
    median: quantile(sorted, 0.5),
    mean,
    upperQuarter: quantile(sorted, 0.75),
    max: sorted.at(-1) ?? 0,
    deviation: Math.sqrt(squares / sorted.length),
  };
}

export interface Bin {
  from: number;
  to: number;
  count: number;
}

/** A step of 1, 2 or 5 times a power of ten, so that the edges are easy to read. */
function readableStep(rough: number): number {
  const power = 10 ** Math.floor(Math.log10(rough));
  return ([1, 2, 5].find((factor) => factor * power >= rough) ?? 10) * power;
}

export function histogram(values: readonly (number | null)[], about = 14): Bin[] {
  const numbers = known(values);
  if (!numbers.length) return [];
  const min = numbers.reduce((a, b) => Math.min(a, b));
  const max = numbers.reduce((a, b) => Math.max(a, b));
  if (min === max) return [{ from: min, to: max, count: numbers.length }];
  const step = readableStep((max - min) / about);
  const first = Math.floor(min / step);
  const bins = Array.from({ length: Math.floor(max / step) - first + 1 }, (_, index) => ({
    from: (first + index) * step,
    to: (first + index + 1) * step,
    count: 0,
  }));
  for (const value of numbers) {
    const bin = bins[Math.min(Math.floor(value / step) - first, bins.length - 1)];
    if (bin) bin.count++;
  }
  return bins;
}
