/** The views of the workspace. The key is the part of the address after #. */
export const VIEWS = {
  map: "Map",
  roofs: "Roofs",
  shade: "Shade",
  charts: "Charts",
  sunlight: "Sunlight",
  budget: "Budget",
  land: "Open land",
  check: "Check",
  report: "Report",
} as const;
export type View = keyof typeof VIEWS;
