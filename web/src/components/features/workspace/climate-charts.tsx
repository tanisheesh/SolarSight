import { BarChart } from "@/components/ui/bar-chart";
import { Block } from "@/components/ui/block";
import { LineChart } from "@/components/ui/line-chart";
import { SaveButton } from "@/components/ui/save-button";
import type { Climate, Seasons, Solar } from "@/lib/analysis";
import { csvFile, monthRows, yearRows } from "@/lib/files";
import { formatPercent, formatWhole } from "@/lib/format";
import { MONTH_LETTERS, MONTHS } from "@/lib/months";

interface ClimateChartsProps {
  solar: Solar;
  climate: Climate;
  seasons: Seasons | null;
}

const MONTH_TICKS = MONTH_LETTERS.map((letter, index) => [index, letter] as const);
const sunlight = (value: number) => `${formatWhole(value)} kWh/m²`;
const celsius = (value: number) => `${value.toFixed(1)} °C`;

/** Sunlight, clouds and heat of a place. Roofs and open land show the same charts. */
export function ClimateCharts({ solar, climate, seasons }: ClimateChartsProps) {
  const years = climate.years;
  const months = (
    <SaveButton
      file={csvFile("months.csv", "All months", () => monthRows(solar, climate, seasons))}
    />
  );
  return (
    <div className="grid gap-x-12 gap-y-12 lg:grid-cols-2">
      <Block title="Energy of one kilowatt" action={months}>
        <BarChart
          caption="Energy of one kilowatt of panels without shade, per month"
          names={MONTHS}
          ticks={MONTH_LETTERS}
          values={solar.monthly_yield_kwh_per_kw}
          format={(value) => `${formatWhole(value)} kWh`}
          highest="Best month"
        />
      </Block>
      <Block title="Sunlight">
        <LineChart
          caption="Sunlight per month"
          names={MONTHS}
          ticks={MONTH_TICKS}
          series={[
            { name: "On the panels", values: climate.monthly_plane_kwh_m2 },
            { name: "On flat ground", values: climate.monthly_ghi_kwh_m2 },
          ]}
          format={sunlight}
        />
      </Block>
      <Block title="Temperature">
        <LineChart
          caption="Temperature per month"
          names={MONTHS}
          ticks={MONTH_TICKS}
          series={
            seasons
              ? [
                  { name: "Ground by day (MODIS)", values: seasons.surface_temperature_c },
                  { name: "Air (NASA POWER)", values: climate.monthly_temperature_c },
                ]
              : [{ name: "Air (NASA POWER)", values: climate.monthly_temperature_c }]
          }
          format={celsius}
        />
      </Block>
      {seasons ? (
        <Block title={`Cloudy satellite views in ${seasons.year}`}>
          <BarChart
            caption="Share of cloudy Sentinel-2 views per month"
            names={MONTHS.map((month, index) => `${month} (${seasons.views[index]} views)`)}
            ticks={MONTH_LETTERS}
            values={seasons.cloudy_share}
            format={(value) => formatPercent(value, 0)}
            highest="Cloudiest"
          />
        </Block>
      ) : null}
      <Block
        title="Sunlight of each year"
        action={
          <SaveButton file={csvFile("years.csv", "Sunlight per year", () => yearRows(climate))} />
        }
      >
        <LineChart
          caption="Sunlight on flat ground per year"
          names={years.map(String)}
          ticks={years.flatMap((year, index) =>
            year % 5 === 0 ? [[index, String(year)] as const] : [],
          )}
          series={[{ name: "On flat ground", values: climate.yearly_ghi_kwh_m2 }]}
          format={sunlight}
        />
      </Block>
    </div>
  );
}
