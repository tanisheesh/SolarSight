"use client";

import { useEffect, useRef, useState } from "react";
import { AreaPicker } from "@/components/features/workspace/area-picker";
import { LandResult } from "@/components/features/workspace/land-result";
import type { ViewProps } from "@/components/features/workspace/views";
import { ViewIntro } from "@/components/ui/block";
import { type AreaRequest, fetchLand, type LandAnalysis } from "@/lib/analysis";

export function LandView({ analysis, roofs, assumptions, onAssumptions }: ViewProps) {
  const [found, setFound] = useState<{ land: LandAnalysis; title: string } | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const request = useRef<AbortController | null>(null);
  useEffect(() => () => request.current?.abort(), []);

  async function analyze(area: AreaRequest, title: string) {
    const controller = new AbortController();
    request.current = controller;
    setBusy(true);
    setError(null);
    try {
      setFound({ land: await fetchLand(area, controller.signal), title });
    } catch (reason) {
      if (!controller.signal.aborted) {
        setError(reason instanceof Error ? reason.message : "The analysis did not work.");
      }
    } finally {
      setBusy(false);
    }
  }

  return (
    <div>
      <ViewIntro title="Open land">
        For panels on the ground: how much of an area is free and not steep, and what a solar park
        there would make. Who owns the land and whether it may be used is not in the data.
      </ViewIntro>
      <AreaPicker
        what="land"
        analysis={analysis}
        roofs={roofs}
        busy={busy}
        error={error}
        onAnalyze={(area, title) => void analyze(area, title)}
        onStop={() => request.current?.abort()}
      />
      {found ? (
        <LandResult {...found} assumptions={assumptions} onAssumptions={onAssumptions} />
      ) : null}
    </div>
  );
}
