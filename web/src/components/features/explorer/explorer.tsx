"use client";

import { MapPin } from "lucide-react";
import { useCallback, useMemo, useRef, useState } from "react";
import { AreaChooser } from "@/components/features/explorer/area-chooser";
import { AssumptionForm } from "@/components/features/explorer/assumption-form";
import { Exports } from "@/components/features/explorer/exports";
import { Legend } from "@/components/features/explorer/legend";
import { MonthChart } from "@/components/features/explorer/month-chart";
import { Progress } from "@/components/features/explorer/progress";
import { RoofDetail } from "@/components/features/explorer/roof-detail";
import { RoofTable } from "@/components/features/explorer/roof-table";
import { SolarMap } from "@/components/features/explorer/solar-map";
import { Summary } from "@/components/features/explorer/summary";
import { useAnalysis } from "@/components/features/explorer/use-analysis";
import { Button } from "@/components/ui/button";
import { Select } from "@/components/ui/select";
import type { Analysis, Place } from "@/lib/analysis";
import { boxAround } from "@/lib/area";
import { DEFAULTS, estimateAll, type Sort, SORTS, sortRoofs, sumUp } from "@/lib/estimate";
import { colorRoofs, type Layer, LAYERS } from "@/lib/layers";

export function Explorer() {
  const { analysis, busy, error, analyze, cancel } = useAnalysis();
  if (!analysis) {
    return (
      <div className="grid h-[60vh] min-h-96 place-items-center rounded-md border border-line bg-panel p-6">
        <p role="status">{error ?? "Loading the map…"}</p>
      </div>
    );
  }
  return (
    <LoadedExplorer
      analysis={analysis}
      busy={busy}
      error={error}
      analyze={analyze}
      cancel={cancel}
    />
  );
}

interface LoadedExplorerProps extends Omit<ReturnType<typeof useAnalysis>, "analysis"> {
  analysis: Analysis;
}

function LoadedExplorer({ analysis, busy, error, analyze, cancel }: LoadedExplorerProps) {
  const [assumptions, setAssumptions] = useState(DEFAULTS);
  const [layer, setLayer] = useState<Layer>("energy");
  const [sort, setSort] = useState<Sort>("energy");
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [choosing, setChoosing] = useState(false);
  const [target, setTarget] = useState<Place | null>(null);
  const center = useRef({
    longitude: (analysis.bbox.west + analysis.bbox.east) / 2,
    latitude: (analysis.bbox.south + analysis.bbox.north) / 2,
  });
  const onMove = useCallback((longitude: number, latitude: number) => {
    center.current = { longitude, latitude };
  }, []);

  function goTo(place: Place) {
    // The map reports its moves, but in a browser without WebGL there is no map to do so.
    onMove(place.longitude, place.latitude);
    setTarget(place);
  }

  const roofs = useMemo(() => estimateAll(analysis, assumptions), [analysis, assumptions]);
  const totals = useMemo(() => sumUp(roofs, assumptions), [roofs, assumptions]);
  const sorted = useMemo(() => sortRoofs(roofs, sort), [roofs, sort]);
  const colored = useMemo(
    () => colorRoofs(analysis.buildings, roofs, layer),
    [analysis, roofs, layer],
  );
  const selected = roofs.find(({ id }) => id === selectedId);

  async function analyzeSquare() {
    const { longitude, latitude } = center.current;
    setSelectedId(null);
    if (await analyze(boxAround(longitude, latitude))) {
      setChoosing(false);
      setTarget(null);
    }
  }

  function panel() {
    if (busy) return <Progress onCancel={cancel} />;
    if (choosing) {
      return (
        <AreaChooser
          onPlace={goTo}
          onAnalyze={() => void analyzeSquare()}
          onCancel={() => setChoosing(false)}
        />
      );
    }
    if (selected) {
      return (
        <RoofDetail roof={selected} count={roofs.length} onClose={() => setSelectedId(null)} />
      );
    }
    return <Summary analysis={analysis} totals={totals} />;
  }

  return (
    <div>
      <div className="mb-3 flex flex-wrap items-center justify-between gap-3">
        <Select label="Colour" value={layer} options={LAYERS} onChange={setLayer} />
        <Legend colored={colored} />
      </div>
      <div className="overflow-hidden rounded-md border border-line lg:grid lg:grid-cols-[1fr_22rem]">
        <div className="h-[55vh] min-h-80 bg-panel lg:h-[36rem]">
          <SolarMap
            roofs={colored.collection}
            area={analysis.bbox}
            selectedId={selectedId}
            onSelect={setSelectedId}
            choosing={choosing}
            onMove={onMove}
            target={target}
          />
        </div>
        <div className="flex flex-col gap-5 border-line p-5 max-lg:border-t lg:max-h-[36rem] lg:overflow-y-auto lg:border-l">
          {error ? (
            <p role="alert" className="border-l-2 border-red-600 pl-3 text-[15px]">
              {error}
            </p>
          ) : null}
          {panel()}
          {!busy && !choosing ? (
            <Button className="mt-auto" onClick={() => setChoosing(true)}>
              <MapPin aria-hidden="true" size={18} />
              Analyse another area
            </Button>
          ) : null}
        </div>
      </div>

      <div className="mt-8">
        <h2 className="mb-3 text-xl font-semibold tracking-tight">Change the assumptions</h2>
        <AssumptionForm value={assumptions} onChange={setAssumptions} />
      </div>

      <div className="mt-10 grid gap-10 lg:grid-cols-[1fr_22rem]">
        <div className="min-w-0">
          <div className="mb-3 flex flex-wrap items-center justify-between gap-3">
            <h2 className="text-xl font-semibold tracking-tight">Best roofs</h2>
            <Select label="Order" value={sort} options={SORTS} onChange={setSort} />
          </div>
          <RoofTable roofs={sorted} selectedId={selectedId} onSelect={setSelectedId} />
        </div>
        <div className="space-y-10">
          <section>
            <h2 className="mb-3 text-xl font-semibold tracking-tight">Through the year</h2>
            <MonthChart
              yields={analysis.solar.monthly_yield_kwh_per_kw}
              annualKwh={totals.annualKwh}
            />
          </section>
          <section>
            <h2 className="mb-3 text-xl font-semibold tracking-tight">Take the data with you</h2>
            <Exports analysis={analysis} roofs={roofs} />
          </section>
        </div>
      </div>
    </div>
  );
}
