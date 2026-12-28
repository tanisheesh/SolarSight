"use client";

import { useMemo, useState } from "react";
import { AreaPicker } from "@/components/features/workspace/area-picker";
import { BudgetView } from "@/components/features/workspace/budget-view";
import { ChartsView } from "@/components/features/workspace/charts-view";
import { CheckView } from "@/components/features/workspace/check-view";
import { LandView } from "@/components/features/workspace/land-view";
import { MapView } from "@/components/features/workspace/map-view";
import { ReportView } from "@/components/features/workspace/report-view";
import { RoofsView } from "@/components/features/workspace/roofs-view";
import { ShadeView } from "@/components/features/workspace/shade-view";
import { SunlightView } from "@/components/features/workspace/sunlight-view";
import { Toolbar } from "@/components/features/workspace/toolbar";
import { useAnalysis } from "@/components/features/workspace/use-analysis";
import { useView, type ViewProps } from "@/components/features/workspace/views";
import type { Analysis } from "@/lib/analysis";
import { DEFAULTS, estimateAll, sumUp } from "@/lib/estimate";
import { filterRoofs, NO_FILTER } from "@/lib/filter";
import { type View, VIEWS } from "@/lib/views";

const COMPONENTS: Record<View, (props: ViewProps) => React.ReactNode> = {
  map: MapView,
  roofs: RoofsView,
  shade: ShadeView,
  charts: ChartsView,
  sunlight: SunlightView,
  budget: BudgetView,
  land: LandView,
  check: CheckView,
  report: ReportView,
};

export function Workspace() {
  const { shown, ...actions } = useAnalysis();
  if (!shown) {
    return (
      <div className="grid h-[60vh] min-h-96 place-items-center rounded-md border border-line bg-panel p-6">
        <p role="status">
          {actions.busy
            ? "Analysing the area of this link. This takes 10 to 40 seconds…"
            : (actions.error ?? "Loading the map…")}
        </p>
      </div>
    );
  }
  return <LoadedWorkspace {...shown} {...actions} />;
}

interface LoadedWorkspaceProps extends Omit<ReturnType<typeof useAnalysis>, "shown"> {
  analysis: Analysis;
  title: string;
}

function LoadedWorkspace({ analysis, title, busy, error, ...actions }: LoadedWorkspaceProps) {
  const view = useView();
  const [assumptions, setAssumptions] = useState(DEFAULTS);
  const [filter, setFilter] = useState(NO_FILTER);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [choosing, setChoosing] = useState(false);

  const roofs = useMemo(() => estimateAll(analysis, assumptions), [analysis, assumptions]);
  const visible = useMemo(() => filterRoofs(roofs, filter), [roofs, filter]);
  const totals = useMemo(() => sumUp(visible, assumptions), [visible, assumptions]);
  const props: ViewProps = {
    analysis,
    title,
    roofs,
    shown: visible,
    totals,
    assumptions,
    onAssumptions: setAssumptions,
    filter,
    onFilter: setFilter,
    selected: roofs.find(({ id }) => id === selectedId) ?? null,
    onSelect: setSelectedId,
  };

  function start() {
    setChoosing(false);
    setSelectedId(null);
    setFilter(NO_FILTER);
  }

  const Shown = COMPONENTS[view];
  return (
    <div>
      <Toolbar
        analysis={analysis}
        title={title}
        choosing={choosing}
        onChoose={() => setChoosing(true)}
        onOpen={async (file) => {
          if (await actions.open(file)) start();
        }}
      />
      {error && !choosing ? (
        <p role="alert" className="mb-5 border-l-2 border-red-600 pl-3 text-[15px]">
          {error}
        </p>
      ) : null}
      {choosing ? (
        <AreaPicker
          what="roofs"
          analysis={analysis}
          roofs={roofs}
          busy={busy}
          error={error}
          onAnalyze={async (area, name) => {
            if (await actions.analyze(area, name)) start();
          }}
          onStop={actions.cancel}
          onClose={() => setChoosing(false)}
        />
      ) : (
        <>
          <nav
            aria-label="Views"
            className="mb-6 overflow-x-auto border-b border-line print:hidden"
          >
            <ul className="flex">
              {(Object.entries(VIEWS) as [View, string][]).map(([name, label]) => (
                <li key={name}>
                  <a
                    href={`#${name}`}
                    aria-current={name === view ? "page" : undefined}
                    className="inline-flex min-h-11 items-center border-b-2 border-transparent px-3 whitespace-nowrap text-quiet hover:text-ink aria-[current]:border-accent aria-[current]:font-medium aria-[current]:text-ink"
                  >
                    {label}
                  </a>
                </li>
              ))}
            </ul>
          </nav>
          {/* A new area starts each view fresh, so that no old choice points at a roof that is gone. */}
          <Shown key={`${view} ${title} ${analysis.generated_on}`} {...props} />
        </>
      )}
    </div>
  );
}
