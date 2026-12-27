"use client";

import { useEffect, useState } from "react";
import { Button } from "@/components/ui/button";

/** Each step with the second at which it usually starts. The server sends no progress. */
const STEPS = [
  [0, "Asking for buildings, sunlight and satellite images"],
  [9, "Reading a year of satellite images for clouds"],
  [18, "Working out the shade on every roof"],
  [40, "This area takes longer than most"],
] as const;

export function Progress({ onCancel }: { onCancel: () => void }) {
  const [seconds, setSeconds] = useState(0);
  useEffect(() => {
    const timer = setInterval(() => setSeconds((value) => value + 1), 1000);
    return () => clearInterval(timer);
  }, []);
  const step = STEPS.findLast(([start]) => seconds >= start)?.[1] ?? STEPS[0][1];

  return (
    <div className="space-y-4">
      <p role="status" className="font-medium">
        {step}…
      </p>
      <div aria-hidden="true" className="h-1 overflow-hidden rounded bg-line">
        <div
          className="h-full bg-accent transition-[width] duration-1000 ease-linear"
          style={{ width: `${Math.min(95, (seconds / 30) * 100)}%` }}
        />
      </div>
      <p className="text-sm text-quiet tabular-nums">
        <span aria-hidden="true">{seconds} s. </span>Usually 10 to 40 seconds.
      </p>
      <Button variant="secondary" onClick={onCancel}>
        Cancel
      </Button>
    </div>
  );
}
