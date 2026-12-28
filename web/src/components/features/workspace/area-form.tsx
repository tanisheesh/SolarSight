"use client";

import { type FormEvent, useState } from "react";
import { PlaceSearch } from "@/components/features/workspace/place-search";
import { Button } from "@/components/ui/button";
import { Field } from "@/components/ui/field";
import { Select } from "@/components/ui/select";
import { Slider } from "@/components/ui/slider";
import type { Place } from "@/lib/analysis";
import type { Size } from "@/lib/area";

export interface AreaOptions {
  size: Size;
  /** Empty: the server takes the last full year, or a tilt that fits the latitude. */
  year: string;
  tilt: string;
}

interface AreaFormProps {
  what: "roofs" | "land";
  value: AreaOptions;
  onChange: (value: AreaOptions) => void;
  maxSideKm: number;
  maxKm2: number;
  newestYear: number;
  onPlace: (place: Place) => void;
  onAnalyze: () => void;
  onCancel?: () => void;
}

const FIRST_YEAR = 2019;
const km = (value: number) => (value < 1 ? `${Math.round(value * 1000)} m` : `${value} km`);

export function AreaForm(props: AreaFormProps) {
  const { what, value, onChange, maxSideKm, maxKm2, newestYear, onPlace } = props;
  const { size, year, tilt } = value;
  const area = size.width * size.height;
  const tooLarge = area > maxKm2;
  const years: Record<string, string> = { "": `Latest (${newestYear})` };
  for (let past = newestYear - 1; past >= FIRST_YEAR; past--) years[past] = String(past);

  return (
    <div className="space-y-5">
      <PlaceSearch onPlace={onPlace} />
      <Coordinates onPlace={onPlace} />
      <div className="space-y-1">
        {(["width", "height"] as const).map((side) => (
          <Slider
            key={side}
            label={side === "width" ? "Width" : "Height"}
            value={size[side]}
            min={0.2}
            max={maxSideKm}
            step={0.1}
            show={km}
            onChange={(next) => onChange({ ...value, size: { ...size, [side]: next } })}
          />
        ))}
        <p
          role={tooLarge ? "alert" : undefined}
          className={`text-sm ${tooLarge ? "border-l-2 border-red-600 pl-3" : "text-quiet"}`}
        >
          {area.toFixed(2)} km² of at most {maxKm2} km²
        </p>
      </div>
      <div className="grid grid-cols-2 items-end gap-3">
        <Select
          stacked
          label="Weather year"
          value={year}
          options={years}
          onChange={(next) => onChange({ ...value, year: next })}
        />
        <Field
          label="Tilt in degrees"
          type="number"
          min={0}
          max={60}
          step={1}
          value={tilt}
          placeholder="automatic"
          onChange={(event) => onChange({ ...value, tilt: event.target.value })}
        />
      </div>
      <div className="flex flex-wrap gap-2">
        <Button onClick={props.onAnalyze} disabled={tooLarge}>
          Analyse {what === "roofs" ? "these roofs" : "this land"}
        </Button>
        {props.onCancel ? (
          <Button variant="secondary" onClick={props.onCancel}>
            Cancel
          </Button>
        ) : null}
      </div>
    </div>
  );
}

function Coordinates({ onPlace }: { onPlace: (place: Place) => void }) {
  const [latitude, setLatitude] = useState("");
  const [longitude, setLongitude] = useState("");

  function go(event: FormEvent) {
    event.preventDefault();
    onPlace({ name: "", latitude: Number(latitude), longitude: Number(longitude) });
  }

  return (
    <form onSubmit={go} className="flex items-end gap-2">
      <Field
        label="Latitude"
        type="number"
        required
        min={-59}
        max={65}
        step="any"
        value={latitude}
        onChange={(event) => setLatitude(event.target.value)}
        placeholder="12.823"
      />
      <Field
        label="Longitude"
        type="number"
        required
        min={-179}
        max={179}
        step="any"
        value={longitude}
        onChange={(event) => setLongitude(event.target.value)}
        placeholder="80.045"
      />
      <Button type="submit" variant="secondary">
        Go
      </Button>
    </form>
  );
}
