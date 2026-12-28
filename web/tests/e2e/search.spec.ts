import { expect, test } from "./fixtures";

const SITE = "https://solarsight.tanisheesh.in";

test("crawlers find the sitemap, and every page in it works", async ({ request }) => {
  const robots = await (await request.get("/robots.txt")).text();
  expect(robots).toContain(`Sitemap: ${SITE}/sitemap.xml`);
  expect(robots).not.toMatch(/^Disallow:\s*\/\s*$/m);

  const sitemap = await (await request.get("/sitemap.xml")).text();
  const pages = [...sitemap.matchAll(/<loc>([^<]+)<\/loc>/g)].map((match) => match[1] ?? "");
  expect(pages.length).toBe(7);
  for (const page of pages) {
    const { pathname } = new URL(page);
    expect((await request.get(pathname)).status()).toBe(200);
  }
  expect(await (await request.get("/llms.txt")).text()).toContain("# SolarSight");
});

test("the IndexNow route shows a key only if one is set", async ({ request }) => {
  const response = await request.get("/indexnow-key.txt");
  expect(response.status()).toBe(process.env.INDEXNOW_KEY?.trim() ? 200 : 404);
});

test("each page has its own title, description and address", async ({ page }) => {
  const seen = new Set<string>();
  for (const path of ["/", "/app", "/paper", "/preprint", "/privacy", "/terms"]) {
    await page.goto(path);
    const title = await page.title();
    expect(title.length).toBeLessThan(60);
    seen.add(title);
    const canonical = await page.locator('link[rel="canonical"]').getAttribute("href");
    expect(canonical).toBe(path === "/" ? SITE : `${SITE}${path}`);
    const description = await page.locator('meta[name="description"]').getAttribute("content");
    expect(description?.length, path).toBeGreaterThanOrEqual(150);
    expect(description?.length, path).toBeLessThanOrEqual(160);
    const robots = await page.locator('meta[name="robots"]').getAttribute("content");
    expect(robots).toBe("index, follow, max-image-preview:large");
  }
  expect(seen.size).toBe(6);
});

test("the preview image and the structured data are valid", async ({ page, request }) => {
  await page.goto("/");
  const image = await page.locator('meta[property="og:image"]').getAttribute("content");
  const { pathname, search } = new URL(image ?? "");
  const response = await request.get(`${pathname}${search}`);
  expect(response.headers()["content-type"]).toBe("image/png");
  await expect(page.locator('meta[property="og:image:width"]')).toHaveAttribute("content", "1200");
  await expect(page.locator('meta[name="twitter:card"]')).toHaveAttribute(
    "content",
    "summary_large_image",
  );

  const raw = await page.locator('script[type="application/ld+json"]').textContent();
  const types = (JSON.parse(raw ?? "") as { "@graph": { "@type": string }[] })["@graph"];
  expect(types.map((entry) => entry["@type"])).toEqual([
    "WebSite",
    "WebApplication",
    "SoftwareSourceCode",
    "VideoObject",
    "Person",
  ]);
});

test("Google Scholar finds the paper with all authors", async ({ page }) => {
  await page.goto("/paper");
  const tag = (name: string) => page.locator(`meta[name="citation_${name}"]`);
  await expect(tag("author")).toHaveCount(3);
  await expect(tag("doi")).toHaveAttribute("content", "10.55041/ISJEM08720");
  await expect(tag("publication_date")).toHaveAttribute("content", "2026/10");
});

test("Google Scholar finds the preprint and its PDF", async ({ page, request }) => {
  await page.goto("/preprint");
  const tag = (name: string) => page.locator(`meta[name="citation_${name}"]`);
  await expect(tag("author")).toHaveCount(2);
  await expect(tag("doi")).toHaveAttribute("content", "10.5281/zenodo.25716608");
  await expect(tag("pdf_url")).toHaveAttribute("content", `${SITE}/preprint.pdf`);
  const pdf = await request.get("/preprint.pdf");
  expect(pdf.headers()["content-type"]).toBe("application/pdf");
});

test("the content policy blocks foreign scripts", async ({ request }) => {
  const { headers } = { headers: (await request.get("/")).headers() };
  const policy = headers["content-security-policy"] ?? "";
  expect(policy).toContain("default-src 'self'");
  expect(policy).toContain("frame-ancestors 'none'");
  expect(policy).not.toContain("jsdelivr");
  expect(headers["x-powered-by"]).toBeUndefined();
});

test("the worker of the map comes from this site", async ({ request }) => {
  const response = await request.get("/maplibre/maplibre-gl-worker.mjs");
  expect(response.headers()["content-type"]).toContain("javascript");
});
