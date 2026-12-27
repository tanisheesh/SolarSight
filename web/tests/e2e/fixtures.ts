import { readFileSync } from "node:fs";
import { test as base, expect } from "@playwright/test";

const DEMO = readFileSync("public/demo/kattankulathur.json", "utf8");
const EMPTY_STYLE = { version: 8, sources: {}, layers: [] };

/** Where a place of the saved area is on the map, which fits the area with 24 px of padding. */
export function pointOnMap(
  [longitude, latitude]: readonly [number, number],
  { width, height }: { width: number; height: number },
): { x: number; y: number } {
  const stretch = 1 / Math.cos((12.823 * Math.PI) / 180);
  const scale = Math.min((width - 48) / 0.01, (height - 48) / (0.006 * stretch));
  return {
    x: width / 2 + (longitude - 80.045) * scale,
    y: height / 2 - (latitude - 12.823) * stretch * scale,
  };
}

/** An answer of the API with the three best roofs, so that it differs from the demo. */
export function smallAnalysis(): string {
  const analysis = JSON.parse(DEMO) as {
    totals: { buildings: number };
    buildings: { features: unknown[] };
  };
  analysis.buildings.features = analysis.buildings.features.slice(0, 3);
  analysis.totals.buildings = 3;
  return JSON.stringify(analysis);
}

/** The Python service and the background map are replaced, so that no test needs the network. */
export const test = base.extend({
  page: async ({ page }, provide) => {
    await page.route("https://tiles.openfreemap.org/**", (route) =>
      route.fulfill({ json: EMPTY_STYLE }),
    );
    await page.route("**/api/health", (route) => route.fulfill({ json: { status: "ok" } }));
    await provide(page);
  },
});

export { expect };
