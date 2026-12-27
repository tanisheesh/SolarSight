import type { ReactNode } from "react";

interface FactsProps {
  items: readonly { name: string; value: ReactNode }[];
}

/** Names on the left, values on the right. */
export function Facts({ items }: FactsProps) {
  return (
    <dl className="divide-y divide-line text-[15px]">
      {items.map(({ name, value }) => (
        <div key={name} className="flex items-baseline justify-between gap-4 py-2">
          <dt className="text-quiet">{name}</dt>
          <dd className="text-right font-medium tabular-nums">{value}</dd>
        </div>
      ))}
    </dl>
  );
}
