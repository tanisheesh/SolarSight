import { Download } from "lucide-react";
import { Button } from "@/components/ui/button";
import type { Analysis } from "@/lib/analysis";
import type { Estimate } from "@/lib/estimate";
import { download, toCsv, toGeoJson, toKml } from "@/lib/export";

interface ExportsProps {
  analysis: Analysis;
  roofs: readonly Estimate[];
}

export function Exports({ analysis, roofs }: ExportsProps) {
  const files = [
    ["CSV", "roofs.csv", "text/csv", () => toCsv(roofs)],
    ["GeoJSON", "roofs.geojson", "application/geo+json", () => toGeoJson(analysis, roofs)],
    ["KML", "roofs.kml", "application/vnd.google-earth.kml+xml", () => toKml(analysis, roofs)],
  ] as const;
  return (
    <div className="flex flex-wrap gap-2">
      {files.map(([label, name, type, make]) => (
        <Button key={label} variant="secondary" onClick={() => download(name, type, make())}>
          <Download aria-hidden="true" size={16} />
          {label}
        </Button>
      ))}
    </div>
  );
}
