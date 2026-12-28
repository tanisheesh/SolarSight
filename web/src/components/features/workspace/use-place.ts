"use client";

import { useCallback, useRef, useState } from "react";
import type { AreaOptions } from "@/components/features/workspace/area-form";
import { positionTitle } from "@/components/features/workspace/use-analysis";
import type { AreaRequest, Box, Place } from "@/lib/analysis";
import { boxAround, centerOf, metersBetween } from "@/lib/area";

const SAME_PLACE_M = 1500;

/** The middle of the map, and the area around it that the visitor is about to analyse. */
export function usePlace(start: Box) {
  const [target, setTarget] = useState<Place | null>(null);
  const [startAt] = useState(() => centerOf(start));
  const center = useRef(startAt);
  const onMove = useCallback((longitude: number, latitude: number) => {
    center.current = [longitude, latitude];
  }, []);

  function goTo(place: Place) {
    // The map reports its moves, but in a browser without WebGL there is no map to do so.
    onMove(place.longitude, place.latitude);
    setTarget(place);
  }

  function request({ size, year, tilt }: AreaOptions): [AreaRequest, string] {
    const [longitude, latitude] = center.current;
    const area = {
      box: boxAround(longitude, latitude, size),
      year: year ? Number(year) : undefined,
      tilt: tilt ? Number(tilt) : undefined,
    };
    const near =
      target?.name &&
      metersBetween([target.longitude, target.latitude], center.current) < SAME_PLACE_M;
    const title = near ? target.name.split(",").slice(0, 2).join(",") : positionTitle(area);
    return [area, title];
  }

  return { target, goTo, onMove, request };
}
