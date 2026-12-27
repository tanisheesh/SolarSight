import study from "@/data/study.json";

/** Written by `solarsight study`. A Python test checks that this copy is the same. */
export const YIELD = study.yield;
export const CASE = study.areas.Kattankulathur;
export const AREA_RESULTS = Object.entries(study.areas).map(([name, area]) => ({ name, ...area }));
