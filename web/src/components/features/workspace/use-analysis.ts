"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import {
  type Analysis,
  type AreaRequest,
  fetchAnalysis,
  fetchDemo,
  parseAnalysis,
} from "@/lib/analysis";
import { centerOf } from "@/lib/area";
import { readLink, toLink } from "@/lib/link";

export const DEMO_TITLE = "Kattankulathur near Chennai";
/** The link of the saved area. It needs no new analysis. */
export const DEMO_LINK = "?area=80.04,12.82,80.05,12.826&year=2025";
const MAX_FILE_BYTES = 20_000_000;

function messageOf(error: unknown): string {
  return error instanceof Error ? error.message : "Something went wrong. Please try again.";
}

export function positionTitle({ box }: AreaRequest): string {
  const [longitude, latitude] = centerOf(box);
  return `Area at ${latitude.toFixed(3)}, ${longitude.toFixed(3)}`;
}

/** Keep the open view (the part after #), and make the address reopen this area. */
function showInAddress(analysis: Analysis): void {
  const { pathname, hash } = window.location;
  window.history.replaceState(null, "", `${pathname}${toLink(analysis)}${hash}`);
}

interface Shown {
  analysis: Analysis;
  title: string;
}

/** The shown analysis: from the address, else the saved one, then what the visitor asks for. */
export function useAnalysis() {
  const [shown, setShown] = useState<Shown | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const request = useRef<AbortController | null>(null);

  const analyze = useCallback(async (area: AreaRequest, title: string): Promise<boolean> => {
    request.current?.abort();
    const controller = new AbortController();
    request.current = controller;
    setBusy(true);
    setError(null);
    try {
      const analysis = await fetchAnalysis(area, controller.signal);
      setShown({ analysis, title });
      showInAddress(analysis);
      return true;
    } catch (reason) {
      if (!controller.signal.aborted) setError(messageOf(reason));
      return false;
    } finally {
      if (request.current === controller) setBusy(false);
    }
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    const showDemo = async () => {
      try {
        const analysis = await fetchDemo(controller.signal);
        setShown((current) => current ?? { analysis, title: DEMO_TITLE });
      } catch (reason) {
        if (!controller.signal.aborted) setError(messageOf(reason));
      }
    };
    const start = async () => {
      const { search } = window.location;
      const linked = search === DEMO_LINK ? null : readLink(search);
      // The saved area still opens when the one of the link cannot be analysed.
      if (linked && (await analyze(linked, positionTitle(linked)))) return;
      if (!controller.signal.aborted) await showDemo();
    };
    void start();
    return () => {
      controller.abort();
      request.current?.abort();
    };
  }, [analyze]);

  const cancel = useCallback(() => {
    request.current?.abort();
    setBusy(false);
  }, []);

  /** Show an analysis that was downloaded before. */
  const open = useCallback(async (file: File): Promise<boolean> => {
    setError(null);
    try {
      if (file.size > MAX_FILE_BYTES) throw new Error("too large");
      const analysis = parseAnalysis(JSON.parse(await file.text()));
      setShown({ analysis, title: positionTitle({ box: analysis.bbox }) });
      showInAddress(analysis);
      return true;
    } catch {
      setError("This is not an analysis.json file from SolarSight.");
      return false;
    }
  }, []);

  return { shown, busy, error, analyze, cancel, open };
}
