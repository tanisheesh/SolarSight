"use client";

import { useSyncExternalStore } from "react";
import type { Analysis } from "@/lib/analysis";
import type { Assumptions, Estimate, Totals } from "@/lib/estimate";
import type { Filter } from "@/lib/filter";
import { type View, VIEWS } from "@/lib/views";

function subscribe(onChange: () => void): () => void {
  window.addEventListener("hashchange", onChange);
  return () => window.removeEventListener("hashchange", onChange);
}

/** The open view is the part of the address after #, so links and the back button work. */
export function useView(): View {
  const hash = useSyncExternalStore(
    subscribe,
    () => window.location.hash.slice(1),
    () => "",
  );
  return Object.hasOwn(VIEWS, hash) ? (hash as View) : "map";
}

/** What every view gets. */
export interface ViewProps {
  analysis: Analysis;
  title: string;
  /** All roofs, best first, with the assumptions of the visitor. */
  roofs: readonly Estimate[];
  /** Those that pass the filter. */
  shown: readonly Estimate[];
  totals: Totals;
  assumptions: Assumptions;
  onAssumptions: (value: Assumptions) => void;
  filter: Filter;
  onFilter: (value: Filter) => void;
  selected: Estimate | null;
  onSelect: (id: string | null) => void;
}
