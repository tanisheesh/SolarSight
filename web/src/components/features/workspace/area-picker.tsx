"use client";

import { useMemo, useState } from "react";
import { AreaForm, type AreaOptions } from "@/components/features/workspace/area-form";
import { Progress } from "@/components/features/workspace/progress";
import { SolarMap } from "@/components/features/workspace/solar-map";
import { usePlace } from "@/components/features/workspace/use-place";
import type { Analysis, AreaRequest } from "@/lib/analysis";
import { LAND_SIZE, MAX_LAND_KM2, MAX_ROOF_KM2, ROOF_SIZE } from "@/lib/area";
import type { Estimate } from "@/lib/estimate";
import { colorRoofs } from "@/lib/layers";

const NO_SELECT = () => {};
const LIMITS = {
  roofs: { size: ROOF_SIZE, maxSideKm: 2, maxKm2: MAX_ROOF_KM2 },
  land: { size: LAND_SIZE, maxSideKm: 20, maxKm2: MAX_LAND_KM2 },
} as const;

/** NASA needs a few weeks to finish a year, so a new one counts from April, as on the server. */
export function lastFullYear(today: Date): number {
  return today.getFullYear() - (today.getMonth() >= 3 ? 1 : 2);
}

interface AreaPickerProps {
  what: "roofs" | "land";
  /** The open area. The map starts there. */
  analysis: Analysis;
  roofs: readonly Estimate[];
  busy: boolean;
  error: string | null;
  onAnalyze: (area: AreaRequest, title: string) => void;
  onStop: () => void;
  onClose?: () => void;
}

/** A map with a form beside it, to choose what is analysed next. */
export function AreaPicker(props: AreaPickerProps) {
  const { what, analysis, roofs, busy, error } = props;
  const { size, maxSideKm, maxKm2 } = LIMITS[what];
  const [options, setOptions] = useState<AreaOptions>({ size, year: "", tilt: "" });
  const place = usePlace(analysis.bbox);
  const known = useMemo(
    () => colorRoofs(analysis.buildings, roofs, "energy", new Set(roofs.map(({ id }) => id))),
    [analysis, roofs],
  );
  return (
    <div className="overflow-hidden rounded-md border border-line lg:grid lg:grid-cols-[1fr_24rem]">
      <div className="h-[45vh] min-h-72 bg-panel lg:h-auto lg:min-h-[36rem]">
        <SolarMap
          roofs={known.collection}
          area={analysis.bbox}
          selectedId={null}
          onSelect={NO_SELECT}
          choice={options.size}
          onMove={place.onMove}
          target={place.target}
        />
      </div>
      <div className="border-line p-5 max-lg:border-t lg:border-l">
        {error ? (
          <p role="alert" className="mb-5 border-l-2 border-red-600 pl-3 text-[15px]">
            {error}
          </p>
        ) : null}
        {busy ? (
          <Progress what={what} onCancel={props.onStop} />
        ) : (
          <AreaForm
            what={what}
            value={options}
            onChange={setOptions}
            maxSideKm={maxSideKm}
            maxKm2={maxKm2}
            newestYear={lastFullYear(new Date())}
            onPlace={place.goTo}
            onAnalyze={() => props.onAnalyze(...place.request(options))}
            onCancel={props.onClose}
          />
        )}
      </div>
    </div>
  );
}
