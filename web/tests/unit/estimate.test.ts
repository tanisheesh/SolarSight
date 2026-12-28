import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";
import { parseAnalysis } from "@/lib/analysis";
import { boxAround, ROOF_SIZE } from "@/lib/area";
import { DEFAULTS, estimateAll, money, sortRoofs, sumUp } from "@/lib/estimate";
import { roofRows, toGeoJson, toKml } from "@/lib/export";
import { formatEnergy, formatRupees, formatSigned } from "@/lib/format";
import { colorRoofs } from "@/lib/layers";
import { toCsvText } from "@/lib/table";

const text = readFileSync(
  new URL("../../public/demo/kattankulathur.json", import.meta.url),
  "utf8",
);
const demo = parseAnalysis(JSON.parse(text));
const roofs = estimateAll(demo, DEFAULTS);
const everyId = new Set(roofs.map(({ id }) => id));

describe("estimate", () => {
  it("gives the numbers of the server for its assumptions", () => {
    demo.buildings.features.forEach(({ properties }, index) => {
      expect(roofs[index]?.panels).toBe(properties.panels);
      const ratio = (roofs[index]?.annual_kwh ?? 0) / properties.annual_kwh;
      expect(Math.abs(ratio - 1)).toBeLessThan(0.001);
    });
  });

  it("adds up the roofs", () => {
    const totals = sumUp(roofs, DEFAULTS);
    expect(totals.roofs).toBe(demo.totals.buildings);
    expect(totals.annualKwh).toBeCloseTo(
      roofs.reduce((sum, roof) => sum + roof.annual_kwh, 0),
      3,
    );
  });

  it("follows the usable part of the roof", () => {
    const half = sumUp(estimateAll(demo, { ...DEFAULTS, usableFraction: 0.35 }), DEFAULTS);
    expect(half.annualKwh / sumUp(roofs, DEFAULTS).annualKwh).toBeCloseTo(0.5, 1);
  });

  it("computes payback like money.py", () => {
    const result = money(10, 14_000, DEFAULTS);
    expect(result.cost).toBe(500_000);
    expect(result.payback).toBeCloseTo(4.719136814841855, 6);
    expect(result.lifetimeNet).toBeCloseTo(2013266.55794685, 2);
    expect(money(10, 100, DEFAULTS).payback).toBeNull();
  });

  it("sorts without changing the list", () => {
    const shade = sortRoofs(roofs, "shade").map((roof) => roof.shading_loss);
    const known = shade.filter((loss) => loss !== null);
    expect(known).toEqual([...known].sort((a, b) => a - b));
    // A roof without a height is not the one with the least shade.
    expect(shade.slice(known.length).every((loss) => loss === null)).toBe(true);
    expect(shade.length - known.length).toBe(demo.totals.without_height);
    expect(roofs[0]?.rank).toBe(1);
  });
});

describe("published score", () => {
  it("is the one of the server for the published weight, and follows another weight", () => {
    expect(roofs.map((roof) => roof.paper_score)).toEqual(
      demo.buildings.features.map(({ properties }) => properties.paper_score),
    );
    const near = estimateAll(demo, { ...DEFAULTS, sunWeight: 0.7000001 });
    near.forEach((roof, index) => {
      expect(roof.paper_score).toBeCloseTo(roofs[index]?.paper_score ?? NaN, 2);
    });
    const cloudsOnly = estimateAll(demo, { ...DEFAULTS, sunWeight: 0 })[0];
    expect(cloudsOnly?.paper_score).toBeCloseTo(1 - (cloudsOnly?.cloud_frequency ?? 0), 6);
  });

  it("puts roofs into the classes that the visitor sets", () => {
    const strict = estimateAll(demo, { ...DEFAULTS, highFrom: 0.95, mediumFrom: 0.9 });
    expect(new Set(strict.map((roof) => roof.score_class))).toContain("low");
    expect(roofs.filter((roof) => (roof.paper_score ?? 0) >= 0.7)).toEqual(
      roofs.filter((roof) => roof.score_class === "high"),
    );
  });
});

describe("input and output", () => {
  it("rejects an incomplete answer", () => {
    for (const broken of [
      null,
      {},
      { ...demo, buildings: { features: [] } },
      { ...demo, solar: { ...demo.solar, tilt_degrees: undefined } },
      { ...demo, climate: { ...demo.climate, years: undefined } },
      { ...demo, seasons: {} },
    ]) {
      expect(() => parseAnalysis(broken)).toThrow("not complete");
    }
  });

  it("makes a square that the API accepts", () => {
    const { west, south, east, north } = boxAround(80.045, 12.823, ROOF_SIZE);
    const width = (east - west) * 111.32 * Math.cos((12.823 * Math.PI) / 180);
    expect(width).toBeCloseTo(0.9, 1);
    expect(width * (north - south) * 111.32).toBeLessThan(1);
  });

  it("writes files that other programs can read", () => {
    const first = roofs[0];
    if (!first) throw new Error("no roof");
    const csv = toCsvText(roofRows([{ ...first, name: '=HYPERLINK("x"), Hall' }])).split("\n");
    expect(csv[1]).toContain(`"'=HYPERLINK(""x""), Hall"`);
    expect(JSON.parse(toGeoJson(demo, roofs)).features).toHaveLength(roofs.length);
    const kml = toKml(demo, [{ ...first, name: "A & <B>" }]);
    expect(kml).toContain("<name>A &amp; &lt;B&gt;</name>");
  });

  it("colours roofs from 0 to 1, and -1 without data", () => {
    const { collection } = colorRoofs(demo.buildings, roofs, "energy", everyId);
    const values = collection.features.map(({ properties }) => properties.value);
    expect(Math.min(...values)).toBe(0);
    expect(Math.max(...values)).toBe(1);
    const unknown = roofs.map((roof) => ({ ...roof, paper_score: null }));
    expect(colorRoofs(demo.buildings, unknown, "score", everyId).low).toBe("no data");
  });

  it("formats numbers", () => {
    expect(formatEnergy(34_492_780)).toBe("34.49 GWh");
    expect(formatRupees(1_134_245_000)).toBe("₹113.42 crore");
    expect(formatSigned(2.1)).toBe("+2.1%");
  });
});
