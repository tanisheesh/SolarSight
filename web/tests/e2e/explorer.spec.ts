import { expect, pointOnMap, smallAnalysis, test } from "./fixtures";

const BEST_ROOF = [80.04173, 12.82235] as const;

test("the saved area opens with its total, map and ranking", async ({ page }) => {
  await page.goto("/");
  const main = page.locator("main");
  await expect(main).toContainText("438 roofs");
  await expect(page.locator("canvas.maplibregl-canvas")).toBeVisible();
  await expect(page.getByRole("table").first().getByRole("row")).toHaveCount(11);
  await page.getByRole("button", { name: "Show more" }).click();
  await expect(main).toContainText("50 of 438 roofs");
});

test("choosing a roof shows its numbers", async ({ page }) => {
  await page.goto("/");
  const roof = page.getByRole("button", { name: "SRM Tech Park" });
  await roof.click();
  await expect(roof).toHaveAttribute("aria-pressed", "true");
  await expect(page.getByRole("heading", { name: "SRM Tech Park" })).toBeVisible();
  await expect(page.locator("main")).toContainText("Number 10 of 438 by energy");
  await page.getByRole("button", { name: "Close and show the whole area" }).click();
  await expect(roof).toHaveAttribute("aria-pressed", "false");
});

test("a click on the map chooses a roof", async ({ page }) => {
  await page.goto("/");
  const canvas = page.locator("canvas.maplibregl-canvas");
  const size = await canvas.boundingBox();
  if (!size) throw new Error("no map");
  // The roofs are drawn a moment after the map appears.
  await expect(async () => {
    await canvas.click({ position: pointOnMap(BEST_ROOF, size) });
    await expect(page.getByText("Number 1 of 438 by energy")).toBeVisible({ timeout: 500 });
  }).toPass({ timeout: 15_000 });
});

test("assumptions change the total at once", async ({ page }) => {
  await page.goto("/");
  const main = page.locator("main");
  await expect(main).toContainText("₹113.42 crore");
  await page.getByRole("slider", { name: /Price per kW/ }).focus();
  await page.keyboard.press("Home");
  await expect(main).toContainText("₹68.05 crore");
});

test("another area can be found and analysed", async ({ page }) => {
  let asked = "";
  await page.route("**/api/places?**", (route) =>
    route.fulfill({
      json: [{ name: "Indiranagar, Bengaluru", latitude: 12.978, longitude: 77.64 }],
    }),
  );
  await page.route("**/api/analyze?**", (route) => {
    asked = route.request().url();
    return route.fulfill({ contentType: "application/json", body: smallAnalysis() });
  });
  await page.goto("/");
  await page.getByRole("button", { name: "Analyse another area" }).click();
  await page.getByRole("searchbox").fill("indiranagar");
  await page.getByRole("button", { name: "Search" }).click();
  await page.getByRole("button", { name: "Indiranagar, Bengaluru" }).click();
  await page.getByRole("button", { name: "Analyse this square" }).click();
  await expect(page.locator("main")).toContainText("from 3 roofs");
  const query = new URL(asked).searchParams;
  expect(Number(query.get("west"))).toBeCloseTo(77.6359, 3);
  expect(Number(query.get("north"))).toBeCloseTo(12.982, 3);
});

test("without a map, the found place is still the one that is analysed", async ({ page }) => {
  let asked = "";
  await page.addInitScript(() => {
    HTMLCanvasElement.prototype.getContext = () => null;
  });
  await page.route("**/api/places?**", (route) =>
    route.fulfill({
      json: [{ name: "Indiranagar, Bengaluru", latitude: 12.978, longitude: 77.64 }],
    }),
  );
  await page.route("**/api/analyze?**", (route) => {
    asked = route.request().url();
    return route.fulfill({ contentType: "application/json", body: smallAnalysis() });
  });
  await page.goto("/");
  await expect(page.getByText("This browser cannot draw the map")).toBeVisible();
  await page.getByRole("button", { name: "Analyse another area" }).click();
  await page.getByRole("searchbox").fill("indiranagar");
  await page.getByRole("button", { name: "Search" }).click();
  await page.getByRole("button", { name: "Indiranagar, Bengaluru" }).click();
  await page.getByRole("button", { name: "Analyse this square" }).click();
  await expect(page.locator("main")).toContainText("from 3 roofs");
  expect(Number(new URL(asked).searchParams.get("west"))).toBeCloseTo(77.6359, 3);
});

test("a failed analysis says why and keeps the map", async ({ page }) => {
  const error = "No building was found in this area. Try a place with more roofs.";
  await page.route("**/api/analyze?**", (route) => route.fulfill({ status: 404, json: { error } }));
  await page.goto("/");
  await page.getByRole("button", { name: "Analyse another area" }).click();
  await page.getByRole("button", { name: "Analyse this square" }).click();
  await expect(page.locator("main").getByRole("alert")).toHaveText(error);
  await page.getByRole("button", { name: "Cancel" }).click();
  await expect(page.locator("main")).toContainText("438 roofs");
});

test("a running analysis can be cancelled", async ({ page }) => {
  await page.route("**/api/analyze?**", () => new Promise<void>(() => {}));
  await page.goto("/");
  await page.getByRole("button", { name: "Analyse another area" }).click();
  await page.getByRole("button", { name: "Analyse this square" }).click();
  await expect(page.getByText("Usually 10 to 40 seconds")).toBeVisible();
  await page.getByRole("button", { name: "Cancel" }).click();
  await expect(page.getByRole("button", { name: "Analyse this square" })).toBeVisible();
});

test("the roofs can be downloaded", async ({ page }) => {
  await page.goto("/");
  for (const [label, file] of [
    ["CSV", "roofs.csv"],
    ["GeoJSON", "roofs.geojson"],
    ["KML", "roofs.kml"],
  ] as const) {
    const started = page.waitForEvent("download");
    await page.getByRole("button", { name: label, exact: true }).click();
    expect((await started).suggestedFilename()).toBe(file);
  }
});
