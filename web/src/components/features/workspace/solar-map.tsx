"use client";

import type { FeatureCollection } from "geojson";
import type { GeoJSONSource, LngLat, Map as MapLibreMap, Popup } from "maplibre-gl";
import "maplibre-gl/dist/maplibre-gl.css";
import { useEffect, useRef, useState } from "react";
import type { Box } from "@/lib/analysis";
import { boxAround, boxFeature, type Size } from "@/lib/area";
import { NO_DATA, RAMPS } from "@/lib/layers";

const STYLES = {
  light: "https://tiles.openfreemap.org/styles/positron",
  dark: "https://tiles.openfreemap.org/styles/dark",
} as const;
const EMPTY: FeatureCollection = { type: "FeatureCollection", features: [] };
const CREDIT =
  'Roofs: OpenStreetMap, <a href="https://sites.research.google/gr/open-buildings/">Google Open Buildings</a>';

type Scheme = keyof typeof STYLES;

interface SolarMapProps {
  /** Features with an `id`, a `value` from 0 to 1 and a `label`. */
  roofs: FeatureCollection;
  area: Box;
  selectedId: string | null;
  onSelect: (id: string) => void;
  /** While choosing, a box of this size in the middle shows what would be analysed. */
  choice: Size | null;
  onMove: (longitude: number, latitude: number) => void;
  /** Changing it moves the map there, for example after a search. */
  target: { longitude: number; latitude: number } | null;
  /** Called with the map when it can be drawn on, and with null when it goes away. */
  onReady?: (map: MapLibreMap | null) => void;
}

function addLayers(map: MapLibreMap, scheme: Scheme): void {
  const [low, middle, high] = RAMPS[scheme];
  const ink = scheme === "light" ? "#231a10" : "#ffffff";
  map.addSource("roofs", { type: "geojson", data: EMPTY, attribution: CREDIT });
  map.addSource("choice", { type: "geojson", data: EMPTY });
  map.addLayer({
    id: "roofs",
    type: "fill",
    source: "roofs",
    paint: {
      "fill-color": [
        "case",
        ["<", ["get", "value"], 0],
        NO_DATA[scheme],
        ["interpolate", ["linear"], ["get", "value"], 0, low, 0.5, middle, 1, high],
      ],
      "fill-outline-color": scheme === "light" ? "#ffffff" : "#15110c",
    },
  });
  map.addLayer({
    id: "selected",
    type: "line",
    source: "roofs",
    filter: ["==", ["get", "id"], ""],
    paint: { "line-color": ink, "line-width": 3 },
  });
  map.addLayer({
    id: "choice",
    type: "line",
    source: "choice",
    paint: { "line-color": ink, "line-width": 2, "line-dasharray": [2, 1.5] },
  });
}

function fit(map: MapLibreMap, area: Box, animate: boolean): void {
  map.fitBounds([area.west, area.south, area.east, area.north], { padding: 24, animate });
}

export function SolarMap(props: SolarMapProps) {
  const { roofs, area, selectedId, choice, target, onReady } = props;
  const container = useRef<HTMLDivElement>(null);
  const [map, setMap] = useState<MapLibreMap | null>(null);
  const [failed, setFailed] = useState(false);
  const latest = useRef(props);
  useEffect(() => {
    latest.current = props;
  });

  // The library is large and needs a browser, so it loads only here.
  useEffect(() => {
    const node = container.current;
    if (!node) return;
    let stopped = false;
    let current: MapLibreMap | null = null;
    const dark = window.matchMedia("(prefers-color-scheme: dark)");

    async function start(element: HTMLDivElement) {
      const { Map, NavigationControl, Popup, setWorkerUrl } = await import("maplibre-gl");
      if (stopped) return;
      setWorkerUrl("/maplibre/maplibre-gl-worker.mjs");
      const scheme: Scheme = dark.matches ? "dark" : "light";
      const { west, south, east, north } = latest.current.area;
      const created = new Map({
        container: element,
        style: STYLES[scheme],
        bounds: [west, south, east, north],
        fitBoundsOptions: { padding: 24 },
        attributionControl: { compact: true },
        cooperativeGestures: true,
        maxZoom: 19,
      });
      current = created;
      created.addControl(new NavigationControl({ showCompass: false }), "top-right");
      // Not "load": that one waits for every tile of the background.
      created.once("style.load", () => {
        if (stopped) return;
        addLayers(created, scheme);
        setMap(created);
      });
      created.on("click", "roofs", (event) => {
        const id: unknown = event.features?.[0]?.properties.id;
        if (typeof id === "string") latest.current.onSelect(id);
      });
      const hint = new Popup({ closeButton: false, closeOnClick: false, offset: 10 });
      created.on("mousemove", "roofs", (event) => {
        created.getCanvas().style.cursor = "pointer";
        showHint(created, hint, event.features?.[0]?.properties.label, event.lngLat);
      });
      created.on("mouseleave", "roofs", () => {
        created.getCanvas().style.cursor = "";
        hint.remove();
      });
      created.on("move", () => {
        const { lng, lat } = created.getCenter();
        latest.current.onMove(lng, lat);
        drawChoice(created, latest.current.choice);
      });
    }

    function run(element: HTMLDivElement) {
      // Without WebGL the map cannot start. The table below has the same data.
      start(element).catch(() => setFailed(true));
    }
    function restart() {
      current?.remove();
      setMap(null);
      if (container.current) run(container.current);
    }

    run(node);
    dark.addEventListener("change", restart);
    return () => {
      stopped = true;
      dark.removeEventListener("change", restart);
      current?.remove();
    };
  }, []);

  useEffect(() => {
    map?.getSource<GeoJSONSource>("roofs")?.setData(roofs);
  }, [map, roofs]);

  useEffect(() => {
    if (map) fit(map, area, !reducedMotion());
  }, [map, area]);

  useEffect(() => {
    map?.setFilter("selected", ["==", ["get", "id"], selectedId ?? ""]);
  }, [map, selectedId]);

  useEffect(() => {
    if (!map) return;
    drawChoice(map, choice);
    showChoice(map, choice);
  }, [map, choice]);

  useEffect(() => {
    onReady?.(map);
    return () => onReady?.(null);
  }, [map, onReady]);

  useEffect(() => {
    if (!map || !target) return;
    map.jumpTo({
      center: [target.longitude, target.latitude],
      zoom: Math.min(Math.max(map.getZoom(), 12), 15),
    });
    showChoice(map, latest.current.choice);
  }, [map, target]);

  return (
    <div className="relative h-full">
      <div
        ref={container}
        role="region"
        aria-label="Map. The view “Roofs” lists the same roofs."
        className="h-full"
      />
      {failed ? (
        <p className="absolute inset-0 grid place-items-center p-6 text-center text-quiet">
          This browser cannot draw the map. All other views still work.
        </p>
      ) : null}
    </div>
  );
}

function drawChoice(map: MapLibreMap, size: Size | null): void {
  const { lng, lat } = map.getCenter();
  const data = size ? boxFeature(boxAround(lng, lat, size)) : EMPTY;
  map.getSource<GeoJSONSource>("choice")?.setData(data);
}

/** Zoom out when a part of the box would be outside the map. */
function showChoice(map: MapLibreMap, size: Size | null): void {
  if (!size) return;
  const { lng, lat } = map.getCenter();
  const box = boxAround(lng, lat, size);
  const view = map.getBounds();
  if (!view.contains([box.west, box.south]) || !view.contains([box.east, box.north])) {
    fit(map, box, false);
  }
}

function showHint(map: MapLibreMap, hint: Popup, text: unknown, position: LngLat): void {
  if (typeof text === "string") hint.setLngLat(position).setText(text).addTo(map);
}

function reducedMotion(): boolean {
  return window.matchMedia("(prefers-reduced-motion: reduce)").matches;
}
