"use client";

import { type FormEvent, useState } from "react";
import { Button } from "@/components/ui/button";
import { Field } from "@/components/ui/field";
import { fetchPlaces, type Place } from "@/lib/analysis";

export function PlaceSearch({ onPlace }: { onPlace: (place: Place) => void }) {
  const [text, setText] = useState("");
  const [places, setPlaces] = useState<Place[]>([]);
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
    <div>
      <p className="mb-3 text-[15px]">
        Find a place, then move the map so that the dashed line surrounds it.
      </p>
      <form onSubmit={search} role="search" className="flex items-end gap-2">
        <Field
          label="Place"
          type="search"
          value={text}
          maxLength={120}
          onChange={(event) => setText(event.target.value)}
          placeholder="Indiranagar, Bengaluru"
          className="min-w-0 flex-1"
        />
        <Button type="submit" variant="secondary" disabled={searching}>
          Search
        </Button>
      </form>
      <p role="status" className="mt-2 text-sm text-quiet empty:hidden">
        {message}
      </p>
      {places.length ? (
        <ul className="mt-2 divide-y divide-line border-y border-line">
          {places.map((place) => (
            <li key={`${place.latitude},${place.longitude}`}>
              <button
                type="button"
                onClick={() => {
                  onPlace(place);
                  setPlaces([]);
                }}
                className="min-h-11 w-full py-2 text-left text-sm hover:text-accent"
              >
                {place.name}
              </button>
            </li>
          ))}
        </ul>
      ) : null}
    </div>
  );
}
