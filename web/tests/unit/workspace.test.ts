import { readFileSync } from "node:fs";
import { strFromU8, unzipSync } from "fflate";
import { describe, expect, it } from "vitest";
import { DEMO_LINK } from "@/components/features/workspace/use-analysis";
import { type LandAnalysis, parseAnalysis } from "@/lib/analysis";
import { compare } from "@/lib/check";
import { DEFAULTS, estimateAll, sumUp } from "@/lib/estimate";
import { filesOf, shadeRows, zipOf } from "@/lib/files";
import { filterRoofs, isFiltered, NO_FILTER } from "@/lib/filter";
import { formatRupees } from "@/lib/format";
import { estimateLand, LAND_PLAN } from "@/lib/land";
import { readLink, toLink } from "@/lib/link";
import { planRoofs } from "@/lib/plan";
import { describe as summarize, histogram } from "@/lib/stats";
import { parseCsv, toCsvText } from "@/lib/table";

const text = readFileSync(
  new URL("../../public/demo/kattankulathur.json", import.meta.url),
  "utf8",
);
const demo = parseAnalysis(JSON.parse(text));
const roofs = estimateAll(demo, DEFAULTS);
const [first, second, third] = roofs;
if (!first || !second || !third) throw new Error("the demo has roofs");

describe("filter", () => {
  it("finds roofs by name, number and size", () => {
    expect(filterRoofs(roofs, NO_FILTER)).toHaveLength(roofs.length);
    expect(isFiltered(NO_FILTER)).toBe(false);
    const named = filterRoofs(roofs, { ...NO_FILTER, text: "srm tech" });
    expect(named.map((roof) => roof.name)).toEqual(["SRM Tech Park"]);
    const large = filterRoofs(roofs, { ...NO_FILTER, minArea: 1000 });
    expect(large.length).toBeGreaterThan(0);
    expect(large.every((roof) => roof.roof_area_m2 >= 1000)).toBe(true);
  });

  it("leaves out an unknown shade only when the shade is limited", () => {
    const sunny = filterRoofs(roofs, { ...NO_FILTER, maxShade: 0.02 });
    expect(sunny.every((roof) => roof.shading_loss !== null && roof.shading_loss <= 0.02)).toBe(
      true,
    );
  });
});

describe("statistics", () => {
  it("describes numbers and counts the unknown ones", () => {
    const found = summarize([4, null, 1, 2, 3]);
    expect(found).toMatchObject({ count: 4, missing: 1, min: 1, max: 4, median: 2.5, mean: 2.5 });
    expect(found?.lowerQuarter).toBeCloseTo(1.75);
    expect(summarize([null])).toBeNull();
  });

  it("puts every value into one bin", () => {
    const areas = roofs.map((roof) => roof.roof_area_m2);
    const bins = histogram(areas);
    expect(bins.reduce((sum, bin) => sum + bin.count, 0)).toBe(areas.length);
    expect(histogram([5, 5, 5])).toEqual([{ from: 5, to: 5, count: 3 }]);
    expect(histogram([0, 10], 5).at(-1)?.count).toBe(1);
    expect(histogram([null])).toEqual([]);
  });
});

describe("budget", () => {
  it("stays within the money and skips what does not fit", () => {
    const budget = third.cost + 1000;
    const steps = planRoofs([first, second, third], budget, 100, "energy");
    expect(steps.map(({ roof }) => roof.id)).toEqual([third.id]);
    expect(steps[0]?.month).toBe(Math.ceil(third.capacity_kw / 100));
    const all = planRoofs(roofs, Infinity, 50, "payback");
    expect(all).toHaveLength(roofs.filter((roof) => roof.capacity_kw > 0).length);
    expect(all.at(-1)?.spent).toBeCloseTo(sumUp(roofs, DEFAULTS).cost, 0);
    expect(planRoofs(roofs, 0, 50, "small")).toEqual([]);
  });
});

describe("open land", () => {
  const land: LandAnalysis = {
    ...demo,
    cover: [
      { code: 60, name: "Bare ground", area_km2: 2, gentle_km2: 1 },
      { code: 40, name: "Crops", area_km2: 3, gentle_km2: 3 },
    ],
  };

  it("counts only the chosen ground that is not steep", () => {
    const result = estimateLand(land, LAND_PLAN, DEFAULTS);
    expect(result.freeKm2).toBe(1);
    expect(result.panels).toBe(Math.floor(350_000 / 1.7));
    expect(result.annualKwh).toBeCloseTo(result.capacityKw * land.solar.yield_kwh_per_kw, 3);
    const crops = estimateLand(land, { ...LAND_PLAN, codes: [40, 60] }, DEFAULTS);
    expect(crops.freeKm2).toBe(4);
  });
});

describe("check against measurements", () => {
  it("finds roofs by ID and by position", () => {
    const [x = 0, y = 0] = [80.04173, 12.82235];
    const csv = `id,latitude,longitude,kwh_per_kw\n${second.id},,,1000\n,${y},${x},2000\nnobody,,,5\n`;
    const result = compare(csv, demo, roofs);
    expect(result.pairs.map(({ roof }) => roof.id)).toEqual([second.id, first.id]);
    expect(result.unmatched).toBe(1);
    expect(result.correlation).toBeNull();
    const [a = 0, b = 0] = [second.yield_kwh_per_kw / 1000 - 1, first.yield_kwh_per_kw / 2000 - 1];
    expect(result.meanDifference).toBeCloseTo((a + b) / 2, 6);
  });

  it("is perfect for its own numbers", () => {
    const rows = roofs.slice(0, 9).map((roof) => `${roof.id},${roof.annual_kwh}`);
    const result = compare(`ID, annual_kwh\n${rows.join("\n")}`, demo, roofs);
    expect(result.unit).toBe("kWh");
    expect(result.correlation).toBeCloseTo(1, 9);
    expect(result.meanAbsoluteDifference).toBeCloseTo(0, 9);
  });

  it("says what is wrong with a file", () => {
    expect(() => compare("id\n1", demo, roofs)).toThrow("annual_kwh or kwh_per_kw");
    expect(() => compare("annual_kwh\n1", demo, roofs)).toThrow("latitude and longitude");
    expect(() => compare("id,annual_kwh\nx,1", demo, roofs)).toThrow("No row");
  });
});

describe("files", () => {
  it("reads its own CSV back", () => {
    const rows = [
      ["a", 'say "hi", then\ngo'],
      ["", "ü"],
    ];
    expect(parseCsv(toCsvText(rows))).toEqual(rows);
    expect(parseCsv("\uFEFFa,b\r\n1,2\r\n\r\n")).toEqual([
      ["a", "b"],
      ["1", "2"],
    ]);
  });

  it("packs every file, and the analysis opens again", () => {
    const files = filesOf(demo, roofs, DEFAULTS);
    const packed = unzipSync(zipOf(files).content() as Uint8Array);
    expect(Object.keys(packed)).toEqual(files.map(({ name }) => name));
    const saved = packed["analysis.json"];
    if (!saved) throw new Error("no analysis");
    expect(parseAnalysis(JSON.parse(strFromU8(saved)))).toEqual(demo);
    const book = unzipSync(packed["roofs.xlsx"] ?? new Uint8Array());
    const sheet = strFromU8(book["xl/worksheets/sheet1.xml"] ?? new Uint8Array());
    expect(sheet.match(/<row>/g)).toHaveLength(roofs.length + 1);
  });

  it("names the building that takes the light", () => {
    const rows = shadeRows(roofs);
    const causes = roofs.reduce((sum, roof) => sum + roof.shaded_by.length, 0);
    expect(causes).toBeGreaterThan(0);
    expect(rows).toHaveLength(causes + 1);
    expect(rows.every((row) => row.length === 7 && row[3] !== "")).toBe(true);
  });
});

describe("link", () => {
  it("knows the one of the saved area", () => {
    expect(toLink(demo)).toBe(DEMO_LINK);
  });

  it("opens the same area again", () => {
    expect(readLink(toLink(demo))).toEqual({ box: demo.bbox, year: 2025, tilt: undefined });
    const tilted = { ...demo, panels: { ...demo.panels, tilt_degrees: 0 } };
    expect(readLink(toLink(tilted))?.tilt).toBe(0);
  });

  it("ignores an address without a full area", () => {
    for (const search of ["", "?area=1,2,3", "?area=1,2,3,x", "?area=,,,", "?year=2025"]) {
      expect(readLink(search)).toBeNull();
    }
  });
});

describe("rupees", () => {
  it("puts the minus before the sign", () => {
    expect(formatRupees(-1134245000)).toBe("−₹113.42 crore");
    expect(formatRupees(250_000)).toBe("₹2.50 lakh");
    expect(formatRupees(-900)).toBe("−₹900");
  });
});
