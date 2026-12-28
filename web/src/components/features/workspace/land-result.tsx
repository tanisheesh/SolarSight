"use client";

import { useState } from "react";
import { AssumptionForm } from "@/components/features/workspace/assumption-form";
import { ClimateCharts } from "@/components/features/workspace/climate-charts";
import { Block } from "@/components/ui/block";
import { Facts } from "@/components/ui/facts";
import { SaveButton } from "@/components/ui/save-button";
import { Slider } from "@/components/ui/slider";
import type { LandAnalysis } from "@/lib/analysis";
import type { Assumptions } from "@/lib/estimate";
import { coverFile } from "@/lib/files";
import {
  formatEnergy,
  formatPercent,
  formatPower,
  formatRupees,
  formatWhole,
  formatYears,
} from "@/lib/format";
import { estimateLand, LAND_PLAN, POSSIBLE_GROUND } from "@/lib/land";

interface LandResultProps {
  land: LandAnalysis;
  title: string;
  assumptions: Assumptions;
  onAssumptions: (value: Assumptions) => void;
}

const km2 = (value: number) => `${value.toFixed(value < 10 ? 3 : 1)} km²`;

export function LandResult({ land, title, assumptions, onAssumptions }: LandResultProps) {
  const [plan, setPlan] = useState(LAND_PLAN);
  const result = estimateLand(land, plan, assumptions);

  function toggle(code: number) {
    const codes = plan.codes.includes(code)
      ? plan.codes.filter((other) => other !== code)
      : [...plan.codes, code];
    setPlan({ ...plan, codes });
  }

  return (
    <div className="mt-10 space-y-12">
      <div className="grid gap-x-12 gap-y-10 lg:grid-cols-2">
        <Block title={title}>
          <p className="text-4xl font-semibold tracking-tight tabular-nums">
            {formatEnergy(result.annualKwh)}
          </p>
          <p className="mt-1 mb-4 text-quiet">
            a year from {km2(result.freeKm2)} of the {land.area_km2.toFixed(2)} km²
          </p>
          <Facts
            items={[
              { name: "Panel capacity", value: formatPower(result.capacityKw) },
              { name: "Panels", value: formatWhole(result.panels) },
              {
                name: "One kilowatt makes",
                value: `${formatWhole(land.solar.yield_kwh_per_kw)} kWh a year`,
              },
              { name: "Cost", value: formatRupees(result.cost) },
              { name: "Payback", value: formatYears(result.payback) },
              { name: "CO₂ avoided", value: `${formatWhole(result.co2Tonnes)} t a year` },
            ]}
          />
          {land.warnings.map((warning) => (
            <p key={warning} className="mt-3 border-l-2 border-accent pl-3 text-sm">
              {warning}
            </p>
          ))}
        </Block>
        <Block title="What covers the ground" action={<SaveButton file={coverFile(land)} />}>
          <p className="mb-3 text-sm text-quiet">
            Tick what panels may stand on. Only ground with a slope of up to 5° counts. The land
            cover is from 2021 (© ESA WorldCover project, contains modified Copernicus Sentinel
            data). Slopes: Copernicus DEM (© DLR, Airbus).
          </p>
          <ul className="divide-y divide-line border-y border-line text-[15px]">
            {land.cover.map(({ code, name, area_km2: size, gentle_km2: gentle }) => {
              const possible = POSSIBLE_GROUND.includes(code);
              return (
                <li key={code}>
                  <label
                    className={`flex min-h-11 items-center gap-3 ${possible ? "cursor-pointer" : "text-quiet"}`}
                  >
                    <input
                      type="checkbox"
                      disabled={!possible}
                      checked={plan.codes.includes(code)}
                      onChange={() => toggle(code)}
                      className="size-4 accent-accent"
                    />
                    <span className="flex-1">{name}</span>
                    <span className="tabular-nums">{formatPercent(size / land.area_km2)}</span>
                    <span className="w-24 text-right tabular-nums">{km2(gentle)}</span>
                  </label>
                </li>
              );
            })}
          </ul>
          <div className="mt-4">
            <Slider
              label="Ground covered by panels"
              value={plan.coverage}
              min={0.2}
              max={0.6}
              step={0.05}
              show={(value) => formatPercent(value, 0)}
              onChange={(coverage) => setPlan({ ...plan, coverage })}
            />
            <p className="text-sm text-quiet">
              The rest is for paths and for the space between the rows. Closer rows shade each
              other, and that loss is not counted here.
            </p>
          </div>
        </Block>
      </div>
      <AssumptionForm
        fields={["moduleWatts", "costPerKw", "tariff"]}
        value={assumptions}
        onChange={onAssumptions}
      />
      <ClimateCharts solar={land.solar} climate={land.climate} seasons={land.seasons} />
    </div>
  );
}
