import { ClimateCharts } from "@/components/features/workspace/climate-charts";
import type { ViewProps } from "@/components/features/workspace/views";
import { ViewIntro } from "@/components/ui/block";
import { Facts } from "@/components/ui/facts";
import { formatPercent, formatWhole } from "@/lib/format";

export function SunlightView({ analysis }: ViewProps) {
  const { solar, climate, seasons, sky } = analysis;
  const facts = [
    { name: "Sunlight on flat ground", value: `${formatWhole(solar.ghi_kwh_m2)} kWh/m² a year` },
    { name: "Sunlight on the panels", value: `${formatWhole(solar.plane_kwh_m2)} kWh/m² a year` },
    { name: "One kilowatt makes", value: `${formatWhole(solar.yield_kwh_per_kw)} kWh a year` },
    { name: "Dim year (1 in 10)", value: formatPercent(solar.low_year_factor) },
  ];
  const more = [
    { name: "Panel tilt", value: `${solar.tilt_degrees}°` },
    { name: "Panels face", value: solar.azimuth_degrees === 180 ? "south" : "north" },
    {
      name: "Cloudy satellite views",
      value:
        sky?.cloud_frequency === null || !sky
          ? "unknown"
          : `${formatPercent(sky.cloud_frequency, 0)} of ${sky.scenes}`,
    },
    {
      name: "Greenery (NDVI)",
      value: sky?.ndvi === null || !sky ? "unknown" : sky.ndvi.toFixed(2),
    },
  ];
  return (
    <div>
      <ViewIntro title="Sunlight">
        Sunlight and air temperature are hours of {solar.weather_year} from NASA POWER, set to the
        level of {solar.climate_years}. Clouds and ground temperature are what satellites saw. They
        are shown for a second look and do not change the energy, because the sunlight already has
        the clouds in it.
      </ViewIntro>
      <div className="mb-12 grid gap-x-12 lg:grid-cols-2">
        <Facts items={facts} />
        <Facts items={more} />
      </div>
      <ClimateCharts solar={solar} climate={climate} seasons={seasons} />
    </div>
  );
}
