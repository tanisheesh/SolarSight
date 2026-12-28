import { expect, pointOnMap, smallAnalysis, test } from "./fixtures";

const BEST_ROOF = [80.04173, 12.82235] as const;

test("the saved area opens with its total, map and ranking", async ({ page }) => {
  await page.goto("/app");
  const main = page.locator("main");
  await expect(main).toContainText("438 roofs");
  await expect(page.locator("canvas.maplibregl-canvas")).toBeVisible();
  await page.getByRole("link", { name: "Roofs", exact: true }).click();
  const rows = page.getByRole("region", { name: "Roofs" }).getByRole("row");
  await expect(rows).toHaveCount(26);
  await page.getByRole("button", { name: "Show more" }).click();
  await expect(rows).toHaveCount(126);
});

test("choosing a roof shows its numbers", async ({ page }) => {
  await page.goto("/app#roofs");
  const roof = page.getByRole("button", { name: "SRM Tech Park" });
  await roof.click();
  await expect(roof).toHaveAttribute("aria-pressed", "true");
  await expect(page.getByRole("heading", { name: "SRM Tech Park" })).toBeVisible();
  await expect(page.locator("main")).toContainText("Number 10 of 438 by energy");
  await page.getByRole("button", { name: "Close and show the whole area" }).click();
  await expect(roof).toHaveAttribute("aria-pressed", "false");
});

test("a click on the map chooses a roof", async ({ page }) => {
  await page.goto("/app");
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
  await page.goto("/app");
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
  await page.goto("/app");
  await page.getByRole("button", { name: "New area" }).click();
  await page.getByRole("searchbox").fill("indiranagar");
  await page.getByRole("button", { name: "Search" }).click();
  await page.getByRole("button", { name: "Indiranagar, Bengaluru" }).click();
  await page.getByRole("button", { name: "Analyse these roofs" }).click();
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
  await page.goto("/app");
  await expect(page.getByText("This browser cannot draw the map")).toBeVisible();
  await page.getByRole("button", { name: "New area" }).click();
  await page.getByRole("searchbox").fill("indiranagar");
  await page.getByRole("button", { name: "Search" }).click();
  await page.getByRole("button", { name: "Indiranagar, Bengaluru" }).click();
  await page.getByRole("button", { name: "Analyse these roofs" }).click();
  await expect(page.locator("main")).toContainText("from 3 roofs");
  expect(Number(new URL(asked).searchParams.get("west"))).toBeCloseTo(77.6359, 3);
});

test("a failed analysis says why and keeps the map", async ({ page }) => {
  const error = "No building was found in this area. Try a place with more roofs.";
  await page.route("**/api/analyze?**", (route) => route.fulfill({ status: 404, json: { error } }));
  await page.goto("/app");
  await page.getByRole("button", { name: "New area" }).click();
  await page.getByRole("button", { name: "Analyse these roofs" }).click();
  await expect(page.locator("main").getByRole("alert")).toHaveText(error);
  await page.getByRole("button", { name: "Cancel" }).click();
  await expect(page.locator("main")).toContainText("438 roofs");
});

test("a running analysis can be cancelled", async ({ page }) => {
  await page.route("**/api/analyze?**", () => new Promise<void>(() => {}));
  await page.goto("/app");
  await page.getByRole("button", { name: "New area" }).click();
  await page.getByRole("button", { name: "Analyse these roofs" }).click();
  await expect(page.getByText("Usually 10 to 40 seconds")).toBeVisible();
  await page.getByRole("button", { name: "Cancel" }).click();
  await expect(page.getByRole("button", { name: "Analyse these roofs" })).toBeVisible();
});

test("the filter counts in every view", async ({ page }) => {
  await page.goto("/app#roofs");
  await page.getByRole("searchbox").fill("srm");
  const note = page.getByText(/Filter: \d+ of 438 roofs/);
  await expect(note).toBeVisible();
  const count = (await note.textContent())?.match(/Filter: (\d+)/)?.[1] ?? "";
  for (const [link, text] of [
    ["Map", `a year from ${count} roofs`],
    ["Budget", `All ${count} shown roofs`],
    ["Report", `Solar energy of ${count} roofs`],
  ] as const) {
    await page.getByRole("link", { name: link, exact: true }).click();
    await expect(page.locator("main")).toContainText(text);
  }
  await page.getByRole("button", { name: "Show all" }).click();
  await expect(page.locator("main")).toContainText("Solar energy of 438 roofs");
});

test("up to four roofs can be compared", async ({ page }) => {
  await page.goto("/app#roofs");
  for (const name of ["Roof 2", "Roof 4", "Roof 8", "Roof 9"]) {
    await page.getByRole("checkbox", { name: `Compare ${name}`, exact: true }).check();
  }
  const table = page.getByRole("region", { name: "Chosen roofs side by side" });
  await expect(table.getByRole("columnheader")).toHaveCount(5);
  await expect(page.getByRole("checkbox", { name: "Compare SRM Tech Park" })).toBeDisabled();
});

test("the weight of the published score can be changed", async ({ page }) => {
  await page.goto("/app#roofs");
  const row = page.getByRole("row").filter({ hasText: "SRM Tech Park" });
  await expect(row).toContainText("0.798");
  await page.getByRole("slider", { name: /Weight of the sunlight/ }).focus();
  await page.keyboard.press("Home");
  await expect(row).toContainText("0.326");
});

test("the shade view names the building in the light", async ({ page }) => {
  await page.goto("/app#shade");
  const table = page.getByRole("region", { name: "Buildings that shade this roof" });
  await expect(table.getByRole("rowheader").first()).toHaveText("Roof 19");
  await page.getByRole("button", { name: /^Roof 228/ }).click();
  await expect(page.getByRole("heading", { name: "Roof 228" })).toBeVisible();
});

test("the budget decides which roofs are in the plan", async ({ page }) => {
  await page.goto("/app#budget");
  const plan = page.getByRole("region", { name: "Roofs of the plan" });
  await expect(plan.getByRole("row")).toHaveCount(4);
  await page.getByRole("spinbutton", { name: "Budget in rupees" }).fill("0");
  await expect(page.getByText("No roof fits into this budget.")).toBeVisible();
});

test("open land gets its own analysis", async ({ page }) => {
  const analysis = JSON.parse(smallAnalysis()) as Record<string, unknown>;
  const cover = [
    { code: 60, name: "Bare ground", area_km2: 1.5, gentle_km2: 1 },
    { code: 40, name: "Crops", area_km2: 2.5, gentle_km2: 2 },
  ];
  await page.route("**/api/land?**", (route) =>
    route.fulfill({ json: { ...analysis, area_km2: 4, cover } }),
  );
  await page.goto("/app#land");
  await page.getByRole("button", { name: "Analyse this land" }).click();
  const main = page.locator("main");
  await expect(main).toContainText("1.000 km² of the 4.00 km²");
  await page.getByRole("checkbox", { name: /Crops/ }).check();
  await expect(main).toContainText("3.000 km² of the 4.00 km²");
});

test("own measurements are compared, and a wrong file is explained", async ({ page }) => {
  await page.goto("/app#check");
  const input = page.getByLabel("CSV file");
  const file = (text: string) => ({
    name: "own.csv",
    mimeType: "text/csv",
    buffer: Buffer.from(text),
  });
  await input.setInputFiles(file("name\nx"));
  await expect(page.locator("main").getByRole("alert")).toContainText("annual_kwh or kwh_per_kw");
  const [longitude, latitude] = BEST_ROOF;
  await input.setInputFiles(
    file(`latitude,longitude,kwh_per_kw\n${latitude},${longitude},1500\n1,1,1500`),
  );
  const table = page.getByRole("region", { name: "Measured and estimated energy" });
  await expect(table.getByRole("row")).toHaveCount(2);
});

test("every file can be downloaded", async ({ page }) => {
  await page.goto("/app#report");
  const buttons = page.getByRole("button", { name: /^Download / });
  await expect(buttons).toHaveCount(10);
  const names: string[] = [];
  for (const button of await buttons.all()) {
    const started = page.waitForEvent("download");
    await button.click();
    names.push((await started).suggestedFilename());
  }
  expect(names).toContain("roofs.xlsx");
  expect(new Set(names).size).toBe(10);
});

// On its own, because Chromium drops the eleventh download within one second.
test("all files can be downloaded as one ZIP", async ({ page }) => {
  await page.goto("/app#report");
  const started = page.waitForEvent("download");
  await page.getByRole("button", { name: "All files as ZIP" }).click();
  expect((await started).suggestedFilename()).toBe("solarsight.zip");
});

test("the map can be saved as an image", async ({ page }) => {
  await page.goto("/app");
  const started = page.waitForEvent("download");
  await page.getByRole("button", { name: "Save the map" }).click();
  expect((await started).suggestedFilename()).toBe("map.png");
});

test("a saved analysis opens again, and another file does not", async ({ page }) => {
  await page.goto("/app");
  const input = page.getByLabel("Open an analysis.json file");
  const file = (body: string) => ({
    name: "analysis.json",
    mimeType: "application/json",
    buffer: Buffer.from(body),
  });
  await input.setInputFiles(file("{}"));
  await expect(page.locator("main").getByRole("alert")).toContainText("not an analysis.json");
  await input.setInputFiles(file(smallAnalysis()));
  await expect(page.locator("main")).toContainText("from 3 roofs");
});

test("a shared link analyses its area", async ({ page }) => {
  let asked = "";
  await page.route("**/api/analyze?**", (route) => {
    asked = route.request().url();
    return route.fulfill({ contentType: "application/json", body: smallAnalysis() });
  });
  await page.goto("/app?area=77.636,12.974,77.644,12.982&year=2024#roofs");
  await expect(page.locator("main")).toContainText("3 of 3 roofs");
  expect(new URL(asked).searchParams.get("year")).toBe("2024");
});

test("the link of the saved area needs no new analysis", async ({ page }) => {
  await page.route("**/api/analyze?**", (route) => route.abort());
  await page.goto("/app");
  await page.context().grantPermissions(["clipboard-read", "clipboard-write"]);
  await page.getByRole("button", { name: "Copy link" }).click();
  await expect(page.getByText("Link copied.")).toBeVisible();
  await page.goto(await page.evaluate(() => navigator.clipboard.readText()));
  await expect(page.locator("main")).toContainText("a year from 438 roofs");
});
