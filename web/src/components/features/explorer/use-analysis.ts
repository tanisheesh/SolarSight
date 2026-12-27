"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { type Analysis, type Box, fetchAnalysis, fetchDemo } from "@/lib/analysis";

function messageOf(error: unknown): string {
  return error instanceof Error ? error.message : "Something went wrong. Please try again.";
}

/** The shown analysis: first the saved one, then what the visitor asks for. */
export function useAnalysis() {
  const [analysis, setAnalysis] = useState<Analysis | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const request = useRef<AbortController | null>(null);

  useEffect(() => {
    const controller = new AbortController();
    fetchDemo(controller.signal)
      .then((demo) => setAnalysis((current) => current ?? demo))
      .catch((reason: unknown) => {
        if (!controller.signal.aborted) setError(messageOf(reason));
      });
    return () => controller.abort();
  }, []);

  const cancel = useCallback(() => {
    request.current?.abort();
    setBusy(false);
  }, []);

  const analyze = useCallback(async (box: Box): Promise<boolean> => {
    request.current?.abort();
    const controller = new AbortController();
    request.current = controller;
    setBusy(true);
    setError(null);
    try {
      setAnalysis(await fetchAnalysis(box, controller.signal));
      return true;
    } catch (reason) {
      if (!controller.signal.aborted) setError(messageOf(reason));
      return false;
    } finally {
      if (request.current === controller) setBusy(false);
    }
  }, []);

  return { analysis, busy, error, analyze, cancel };
}
