export const SITE_NAME = "SolarSight";
export const SITE_URL = (
  process.env.NEXT_PUBLIC_APP_URL || "https://solarsight.tanisheesh.in"
).replace(/\/$/, "");
export const REPO_URL = "https://github.com/tanisheesh/SolarSight";
export const VERSION = "1.0.0";
export const TAGLINE = "Which roofs should get solar panels first?";
export const DESCRIPTION =
  "SolarSight finds every roof in a neighbourhood, estimates the solar energy each one can make in a year, and ranks them, using free satellite and map data.";
export const CONTACT_EMAIL = "hi@tanisheesh.in";
export const LAST_UPDATED = "2026-12-28";

export function docUrl(path: string): string {
  return `${REPO_URL}/blob/main/${path}`;
}
