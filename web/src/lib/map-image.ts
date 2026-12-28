import type { Map as MapLibreMap } from "maplibre-gl";

const CREDIT =
  "Map: OpenFreeMap, OpenMapTiles, © OpenStreetMap. Roofs: OpenStreetMap, Google Open Buildings.";
const MARGIN = 24;
const HEAD = 84;
const FOOT = 40;

interface MapText {
  title: string;
  layer: string;
  low: string;
  high: string;
}

function color(name: string): string {
  return getComputedStyle(document.documentElement).getPropertyValue(name).trim();
}

/** The map as it is on the screen, with a title, the colour scale and the credits. */
export function drawMapImage(map: MapLibreMap, text: MapText): Promise<Blob> {
  return new Promise((resolve, reject) => {
    // The picture of the map can only be read in the moment in which it is drawn.
    map.once("render", () => {
      const source = map.getCanvas();
      const scale = source.width / source.clientWidth;
      const canvas = document.createElement("canvas");
      canvas.width = source.width;
      canvas.height = source.height + (HEAD + FOOT) * scale;
      const pen = canvas.getContext("2d");
      if (!pen) return reject(new Error("The image could not be drawn."));
      pen.fillStyle = color("--page");
      pen.fillRect(0, 0, canvas.width, canvas.height);
      pen.drawImage(source, 0, HEAD * scale);
      pen.scale(scale, scale);
      const width = canvas.width / scale;
      const font = getComputedStyle(document.body).fontFamily;

      pen.fillStyle = color("--ink");
      pen.font = `600 20px ${font}`;
      pen.fillText(text.title, MARGIN, 34, width - 2 * MARGIN);
      pen.font = `14px ${font}`;
      pen.fillStyle = color("--quiet");
      const start = `${text.layer}: ${text.low}`;
      pen.fillText(start, MARGIN, 62);
      const left = MARGIN + pen.measureText(start).width + 8;
      const ramp = pen.createLinearGradient(left, 0, left + 120, 0);
      ["--ramp-low", "--ramp-middle", "--ramp-high"].forEach((name, index) =>
        ramp.addColorStop(index / 2, color(name)),
      );
      pen.fillStyle = ramp;
      pen.fillRect(left, 52, 120, 10);
      pen.fillStyle = color("--quiet");
      pen.fillText(text.high, left + 128, 62);
      pen.font = `11px ${font}`;
      pen.fillText(CREDIT, MARGIN, canvas.height / scale - 16, width - 2 * MARGIN);
      canvas.toBlob((blob) =>
        blob ? resolve(blob) : reject(new Error("The image could not be saved.")),
      );
    });
    map.triggerRepaint();
  });
}
