import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "./fixtures";

const PAGES = [
  { path: "/", status: 200 },
  ...["", "#roofs", "#shade", "#charts", "#sunlight", "#budget", "#land", "#check", "#report"].map(
    (view) => ({ path: `/app${view}`, status: 200 }),
  ),
  { path: "/paper", status: 200 },
  { path: "/preprint", status: 200 },
  { path: "/privacy", status: 200 },
  { path: "/terms", status: 200 },
  { path: "/no-such-page", status: 404 },
];

for (const { path, status } of PAGES) {
  for (const colorScheme of ["light", "dark"] as const) {
    test(`${path} works in ${colorScheme} mode`, async ({ page }) => {
      const problems: string[] = [];
      page.on("console", (message) => {
        const expected = status === 404 && message.text().includes("404");
        if (message.type() === "error" && !expected) problems.push(message.text());
      });
      page.on("pageerror", (error) => problems.push(error.message));

      await page.emulateMedia({ colorScheme });
      const response = await page.goto(path, { waitUntil: "networkidle" });
      expect(response?.status()).toBe(status);
      await expect(page.locator("h1")).toHaveCount(1);
      if (path.startsWith("/app")) {
        await expect(page.getByRole("navigation", { name: "Views" })).toBeVisible();
      }

      const overflow = await page.evaluate(
        () => document.documentElement.scrollWidth > window.innerWidth,
      );
      expect(overflow).toBe(false);

      const { violations } = await new AxeBuilder({ page })
        .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"])
        .analyze();
      expect(violations.map(({ id, nodes }) => `${id}: ${nodes[0]?.html}`)).toEqual([]);
      expect(problems).toEqual([]);
    });
  }
}

test("the forms and the roof panel are accessible too", async ({ page }) => {
  await page.goto("/app#roofs");
  const check = async () => {
    const { violations } = await new AxeBuilder({ page }).analyze();
    expect(violations.map(({ id, nodes }) => `${id}: ${nodes[0]?.html}`)).toEqual([]);
  };
  await page.getByRole("button", { name: "Roof 2", exact: true }).click();
  await check();
  await page.getByRole("button", { name: "New area" }).click();
  await check();
});

test("the footer shows the year, the author, support links and the live status", async ({
  page,
}) => {
  await page.goto("/");
  const footer = page.locator("footer");
  await expect(footer).toContainText(String(new Date().getFullYear()));
  for (const href of [
    "https://tanisheesh.in",
    "https://github.com/sponsors/tanisheesh",
    "https://buymeacoffee.com/tanisheesh",
    "/api-docs",
    "/privacy",
    "/terms",
  ]) {
    await expect(footer.locator(`a[href="${href}"]`)).toBeVisible();
  }
  await expect(footer).toContainText("All Systems Functional");
});

test("the footer says so when the health check fails", async ({ page }) => {
  await page.route("**/api/health", (route) => route.fulfill({ status: 503, body: "{}" }));
  await page.goto("/");
  await expect(page.locator("footer")).toContainText("System Degraded");
});

for (const colorScheme of ["light", "dark"] as const) {
  test(`the picture on the home page loads in ${colorScheme} mode`, async ({ page }) => {
    await page.emulateMedia({ colorScheme });
    await page.goto("/");
    const picture = page.getByRole("img", { name: /^The workspace of SolarSight/ });
    await expect
      .poll(() => picture.evaluate((image: HTMLImageElement) => image.naturalWidth))
      .toBeGreaterThan(0);
    // The image service of Next.js works here, but not on the host.
    const file = await picture.evaluate((image: HTMLImageElement) => image.currentSrc);
    expect(file).toMatch(new RegExp(`/workspace-${colorScheme}-\\d+\\.webp$`));
  });
}

test("the video on the home page can be played", async ({ page, request }) => {
  await page.goto("/");
  const video = page.getByLabel("SolarSight in 25 seconds").locator("source");
  const response = await request.get((await video.getAttribute("src")) ?? "");
  expect(response.headers()["content-type"]).toBe("video/mp4");
  const poster = await page.locator("video").getAttribute("poster");
  expect((await request.get(poster ?? "")).headers()["content-type"]).toBe("image/jpeg");
});
