import type { Colored } from "@/lib/layers";

export function Legend({ colored }: { colored: Colored }) {
  return (
    <div className="flex items-center gap-2 text-sm text-quiet tabular-nums">
      <span>{colored.low}</span>
      <span aria-hidden="true" className="ramp h-2.5 w-24 rounded-sm sm:w-32" />
      <span className="sr-only">to</span>
      <span>{colored.high}</span>
    </div>
  );
}
