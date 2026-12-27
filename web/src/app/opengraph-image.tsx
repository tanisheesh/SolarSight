import { ImageResponse } from "next/og";
import { CASE } from "@/data/study";
import { formatEnergy, formatPower, formatWhole } from "@/lib/format";
import { SITE_NAME, SITE_URL, TAGLINE } from "@/lib/site";

export const alt = `${SITE_NAME}: ${TAGLINE}`;
export const size = { width: 1200, height: 630 };
export const contentType = "image/png";

const ACCENT = "#F2A23A";
const QUIET = "#B9AB99";
const FACTS = [
  [formatWhole(CASE.totals.buildings), "roofs in Kattankulathur"],
  [formatPower(CASE.totals.capacity_kw), "of panels fit on them"],
  [formatEnergy(CASE.totals.annual_kwh), "of energy a year"],
] as const;

export default function OpengraphImage() {
  return new ImageResponse(
    <div
      style={{
        width: "100%",
        height: "100%",
        display: "flex",
        flexDirection: "column",
        justifyContent: "space-between",
        padding: "64px 80px",
        backgroundColor: "#15110C",
        color: "#F0E9DF",
      }}
    >
      <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
        <div style={{ display: "flex", fontSize: 34, color: ACCENT }}>{SITE_NAME}</div>
        <div style={{ display: "flex", fontSize: 72, lineHeight: 1.1, letterSpacing: -2 }}>
          {TAGLINE}
        </div>
      </div>
      <div style={{ display: "flex", borderTop: "1px solid #3A3025", paddingTop: 28 }}>
        {FACTS.map(([value, label]) => (
          <div key={label} style={{ display: "flex", flexDirection: "column", width: 346 }}>
            <div style={{ display: "flex", fontSize: 54 }}>{value}</div>
            <div style={{ display: "flex", fontSize: 26, color: QUIET }}>{label}</div>
          </div>
        ))}
      </div>
      <div style={{ display: "flex", justifyContent: "space-between", fontSize: 26 }}>
        <div style={{ display: "flex", color: ACCENT }}>{new URL(SITE_URL).host}</div>
        <div style={{ display: "flex", color: QUIET }}>by Tanish Poddar</div>
      </div>
    </div>,
    size,
  );
}
