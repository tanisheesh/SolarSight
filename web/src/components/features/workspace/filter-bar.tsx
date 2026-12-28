"use client";

import type { ViewProps } from "@/components/features/workspace/views";
import { Field } from "@/components/ui/field";
import { Select } from "@/components/ui/select";
import { Slider } from "@/components/ui/slider";
import { CLASSES } from "@/lib/estimate";
import { isFiltered, NO_FILTER } from "@/lib/filter";
import { formatPercent, formatWhole } from "@/lib/format";

type FilterProps = Pick<ViewProps, "analysis" | "roofs" | "shown" | "filter" | "onFilter">;

export function FilterBar({ analysis, filter, onFilter }: FilterProps) {
  const sources = Object.fromEntries(
    Object.keys(analysis.footprint_sources).map((name) => [name, name]),
  );
  return (
    <div className="grid items-end gap-x-6 gap-y-3 sm:grid-cols-2 lg:grid-cols-5">
      <Field
        label="Name, number or ID"
        type="search"
        value={filter.text}
        onChange={(event) => onFilter({ ...filter, text: event.target.value })}
        placeholder="Tech Park"
      />
      <Select
        stacked
        label="Outline from"
        value={filter.source}
        options={{ all: "All maps", ...sources }}
        onChange={(source) => onFilter({ ...filter, source })}
      />
      <Select
        stacked
        label="Class of the published score"
        value={filter.scoreClass}
        options={{ all: "All classes", ...CLASSES }}
        onChange={(scoreClass) => onFilter({ ...filter, scoreClass })}
      />
      <Slider
        label="At least"
        value={filter.minArea}
        min={0}
        max={2000}
        step={25}
        show={(value) => `${formatWhole(value)} m²`}
        onChange={(minArea) => onFilter({ ...filter, minArea })}
      />
      <Slider
        label="Shade at most"
        value={filter.maxShade}
        min={0}
        max={1}
        step={0.01}
        show={(value) => (value === 1 ? "any" : formatPercent(value, 0))}
        onChange={(maxShade) => onFilter({ ...filter, maxShade })}
      />
    </div>
  );
}

/** Says so when roofs are hidden. The filter is set in the view "Roofs" and counts everywhere. */
export function FilterNote({ roofs, shown, filter, onFilter }: FilterProps) {
  if (!isFiltered(filter)) return null;
  return (
    <p role="status" className="mb-3 flex flex-wrap items-center gap-x-3 text-sm">
      Filter: {formatWhole(shown.length)} of {formatWhole(roofs.length)} roofs.
      <button
        type="button"
        onClick={() => onFilter(NO_FILTER)}
        className="min-h-11 underline underline-offset-4"
      >
        Show all
      </button>
    </p>
  );
}
