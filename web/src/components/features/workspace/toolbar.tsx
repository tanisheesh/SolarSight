"use client";

import { FolderOpen, Link2, MapPin } from "lucide-react";
import { useRef, useState } from "react";
import { Button } from "@/components/ui/button";
import type { Analysis } from "@/lib/analysis";
import { formatWhole } from "@/lib/format";
import { toLink } from "@/lib/link";

interface ToolbarProps {
  analysis: Analysis;
  title: string;
  choosing: boolean;
  onChoose: () => void;
  onOpen: (file: File) => Promise<void>;
}

export function Toolbar({ analysis, title, choosing, onChoose, onOpen }: ToolbarProps) {
  const input = useRef<HTMLInputElement>(null);
  const [message, setMessage] = useState("");

  async function share() {
    const { origin, pathname, hash } = window.location;
    const link = `${origin}${pathname}${toLink(analysis)}${hash}`;
    try {
      await navigator.clipboard.writeText(link);
      setMessage("Link copied. It opens this area, without your changes to prices and filters.");
    } catch {
      setMessage(link); // Without access to the clipboard, the visitor copies it by hand.
    }
  }

  return (
    <div className="mb-4 print:hidden">
      <div className="flex flex-wrap items-center justify-between gap-x-6 gap-y-3">
        <div className="min-w-0">
          <p className="text-xl font-semibold tracking-tight">{title}</p>
          <p className="text-sm text-quiet">
            {formatWhole(analysis.totals.buildings)} roofs on {analysis.area_km2.toFixed(2)} km²,
            weather of {analysis.solar.weather_year}
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Button onClick={onChoose} disabled={choosing}>
            <MapPin aria-hidden="true" size={17} />
            New area
          </Button>
          <Button variant="secondary" onClick={() => void share()}>
            <Link2 aria-hidden="true" size={17} />
            Copy link
          </Button>
          <Button variant="secondary" onClick={() => input.current?.click()}>
            <FolderOpen aria-hidden="true" size={17} />
            Open a file
          </Button>
          <input
            ref={input}
            type="file"
            accept=".json,application/json"
            aria-label="Open an analysis.json file"
            tabIndex={-1}
            onChange={(event) => {
              const file = event.target.files?.[0];
              event.target.value = "";
              if (file) void onOpen(file);
            }}
            className="hidden"
          />
        </div>
      </div>
      <p role="status" className="mt-2 text-sm break-all text-quiet empty:hidden">
        {message}
      </p>
    </div>
  );
}
