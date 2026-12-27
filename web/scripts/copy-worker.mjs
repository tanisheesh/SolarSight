// MapLibre draws in a web worker that the browser loads from its own address.
// The copy is made at build time, so that it always fits the installed version.
import { copyFileSync, mkdirSync } from "node:fs";

const folder = new URL("../public/maplibre/", import.meta.url);
const file = "maplibre-gl-worker.mjs";
mkdirSync(folder, { recursive: true });
copyFileSync(
  new URL(`../node_modules/maplibre-gl/dist/${file}`, import.meta.url),
  new URL(file, folder),
);
