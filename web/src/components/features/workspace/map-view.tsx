"use client";

import type { Map as MapLibreMap } from "maplibre-gl";
import { ImageDown } from "lucide-react";
import { useCallback, useMemo, useRef, useState } from "react";
import { FilterNote } from "@/components/features/workspace/filter-bar";
import { Legend } from "@/components/features/workspace/legend";
import { RoofDetail } from "@/components/features/workspace/roof-detail";
import { SolarMap } from "@/components/features/workspace/solar-map";
import { Summary } from "@/components/features/workspace/summary";
import type { ViewProps } from "@/components/features/workspace/views";
import { AssumptionForm } from "@/components/features/workspace/assumption-form";
import { Button } from "@/components/ui/button";
import { Select } from "@/components/ui/select";
import { saveBlob } from "@/lib/files";
import { colorRoofs, type Layer, LAYERS } from "@/lib/layers";
import { drawMapImage } from "@/lib/map-image";

export function MapView(props: ViewProps) {
  const { analysis, title, roofs, shown, totals, selected, onSelect } = props;
  const [layer, setLayer] = useState<Layer>("energy");
  const [canSave, setCanSave] = useState(false);
  const map = useRef<MapLibreMap | null>(null);
  const colored = useMemo(
    () => colorRoofs(analysis.buildings, roofs, layer, new Set(shown.map(({ id }) => id))),
    [analysis, roofs, shown, layer],
  );
  const onReady = useCallback((ready: MapLibreMap | null) => {
    map.current = ready;
    setCanSave(ready !== null);
  }, []);
  const ignoreMove = useCallback(() => {}, []);

  async function saveImage() {
    if (!map.current) return;
    const text = { title, layer: LAYERS[layer], low: colored.low, high: colored.high };
    saveBlob("map.png", await drawMapImage(map.current, text));
  }

  return (
    <div>
      <div className="mb-3 flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-3">
          <Select label="Colour" value={layer} options={LAYERS} onChange={setLayer} />
          <Legend colored={colored} />
        </div>
        <Button variant="secondary" onClick={() => void saveImage()} disabled={!canSave}>
          <ImageDown aria-hidden="true" size={17} />
          Save the map
        </Button>
      </div>
      <FilterNote {...props} />
      <div className="overflow-hidden rounded-md border border-line lg:grid lg:grid-cols-[1fr_22rem]">
        <div className="h-[55vh] min-h-80 bg-panel lg:h-[calc(100dvh-14rem)] lg:min-h-[32rem]">
          <SolarMap
            roofs={colored.collection}
            area={analysis.bbox}
            selectedId={selected?.id ?? null}
            onSelect={onSelect}
            choice={null}
            onMove={ignoreMove}
            target={null}
            onReady={onReady}
          />
        </div>
        <div className="border-line p-5 max-lg:border-t lg:max-h-[max(32rem,calc(100dvh-14rem))] lg:overflow-y-auto lg:border-l">
          {selected ? (
            <RoofDetail
              roof={selected}
              count={roofs.length}
              lifetimeYears={props.assumptions.lifetimeYears}
              onClose={() => onSelect(null)}
            />
          ) : (
            <Summary
              analysis={analysis}
              totals={totals}
              unknown={shown.filter((roof) => roof.shading_loss === null).length}
            />
          )}
        </div>
      </div>
      <section className="mt-8">
        <h2 className="mb-3 text-lg font-semibold tracking-tight">Assumptions</h2>
        <AssumptionForm
          fields={["usableFraction", "moduleWatts", "costPerKw", "tariff"]}
          value={props.assumptions}
          onChange={props.onAssumptions}
        />
      </section>
    </div>
  );
}
