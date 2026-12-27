"use client";

import { type FormEvent, useState } from "react";
import { Button } from "@/components/ui/button";
import { fetchPlaces, type Place } from "@/lib/analysis";
import { SIDE_KM } from "@/lib/area";

interface AreaChooserProps {
  onPlace: (place: Place) => void;
  onAnalyze: () => void;
  onCancel: () => void;
}

export function AreaChooser({ onPlace, onAnalyze, onCancel }: AreaChooserProps) {
  const [text, setText] = useState("");
  const [places, setPlaces] = useState<Place[] | null>(null);
  const [message, setMessage] = useState("");
  const [searching, setSearching] = useState(false);

  async function search(event: FormEvent) {
    event.preventDefault();
    if (text.trim().length < 2) return;
    setSearching(true);
    setMessage("");
    try {
      const found = await fetchPlaces(text.trim());
      setPlaces(found);
      if (!found.length) setMessage("No place found. Try another spelling or add the city.");
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "The search did not work.");
    } finally {
      setSearching(false);
    }
  }

  return (
    <div className="space-y-4">
      <form onSubmit={search} role="search">
        <label htmlFor="place" className="text-sm text-quiet">
          Find a place, then move the map so that the dashed square covers it
        </label>
        <div className="mt-2 flex gap-2">
          <input
            id="place"
            type="search"
            value={text}
            maxLength={120}
            onChange={(event) => setText(event.target.value)}
            placeholder="Indiranagar, Bengaluru"
            className="min-h-11 w-full min-w-0 rounded-md border border-line bg-page px-3 text-base placeholder:text-quiet"
          />
          <Button type="submit" variant="secondary" disabled={searching}>
            Search
          </Button>
        </div>
      </form>
      <p role="status" className="text-sm text-quiet empty:hidden">
        {message}
      </p>
      {places?.length ? (
        <ul className="divide-y divide-line border-y border-line">
          {places.map((place) => (
            <li key={`${place.latitude},${place.longitude}`}>
              <button
                type="button"
                onClick={() => {
                  onPlace(place);
                  setPlaces(null);
                }}
                className="min-h-11 w-full py-2 text-left text-sm hover:text-accent"
              >
                {place.name}
              </button>
            </li>
          ))}
        </ul>
      ) : null}
      <div className="flex flex-wrap gap-2">
        <Button onClick={onAnalyze}>Analyse this square</Button>
        <Button variant="secondary" onClick={onCancel}>
          Cancel
        </Button>
      </div>
      <p className="text-sm text-quiet">
        The square is {SIDE_KM * 1000} m wide. An analysis takes 10 to 40 seconds.
      </p>
    </div>
  );
}
