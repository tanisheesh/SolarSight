import type { Metadata } from "next";
import { AccuracyTable } from "@/components/features/accuracy";
import { Explorer } from "@/components/features/explorer/explorer";
import { JsonLd } from "@/components/ui/json-ld";
import { Section } from "@/components/ui/section";
import { TextLink } from "@/components/ui/text-link";
import { YIELD } from "@/data/study";
import { DESCRIPTION, docUrl, TAGLINE } from "@/lib/site";
import { homeJsonLd } from "@/lib/structured-data";

export const metadata: Metadata = {
  description: DESCRIPTION,
  alternates: { canonical: "/" },
};

const STEPS = [
  {
    title: "Find the roofs",
    text: "Outlines come from OpenStreetMap. Google Open Buildings adds those that the map does not have. The two are moved onto each other first, so that no building counts twice.",
  },
  {
    title: "Measure the sunlight",
    text: "NASA POWER gives the sunlight of every hour, with the clouds in it. Each month is set to its average since 2001, because a single year can be unusually bright or dim.",
  },
  {
    title: "Work out the shade",
    text: "For every roof, the model looks in 72 directions for taller buildings within 150 m, and removes the sunlight that they block over the year.",
  },
  {
    title: "Turn light into energy",
    text: "Panels are placed in rows on the usable part of the roof. Heat, wiring and the inverter take their share. Then come cost, savings and payback.",
  },
] as const;

const LIMITS = [
  "Every roof is treated as flat, because no free source has the shape of roofs. A pitched roof can give more or less.",
  "Tanks, stairs and trees are not measured one by one. The usable part of the roof stands for them, and it changes the total more than anything else.",
  "Building heights are from 2023. A roof without a height gets no shade.",
  "Sunlight is the same for all roofs of one neighbourhood. The difference between roofs comes from their size and their shade.",
  "Prices are averages for India. Get a quote and a site visit before you buy.",
] as const;

export default function HomePage() {
  return (
    <main id="main" className="mx-auto w-full max-w-6xl flex-1 px-5 pt-10 pb-6 sm:pt-14">
      <JsonLd data={homeJsonLd} />
      <h1 className="max-w-3xl text-3xl leading-tight font-semibold tracking-tight sm:text-5xl">
        {TAGLINE}
      </h1>
      <p className="mt-4 mb-10 max-w-2xl text-lg leading-8 text-quiet">
        SolarSight finds every roof in a neighbourhood, estimates the energy that solar panels on it
        would make, and ranks them. You see Kattankulathur near Chennai. Any other place works too.
      </p>
      <Explorer />

      <div className="mt-20">
        <Section id="method" title="How it works">
          <ol className="grid gap-x-10 gap-y-8 sm:grid-cols-2">
            {STEPS.map(({ title, text }) => (
              <li key={title}>
                <h3 className="font-semibold">{title}</h3>
                <p className="mt-1 leading-7 text-quiet">{text}</p>
              </li>
            ))}
          </ol>
          <p className="mt-8 max-w-2xl leading-7 text-quiet">
            Sentinel-2 images show how often clouds hide each spot. That is a layer to look at, not
            a second discount: the sunlight data already has the clouds in it. The full method is in
            the <TextLink href={docUrl("docs/ARCHITECTURE.md")}>documentation</TextLink>.
          </p>
        </Section>

        <Section
          id="accuracy"
          title="How close is it?"
          intro={
            <>
              The Global Solar Atlas of the World Bank is an independent model. At twelve places,
              the energy of one kilowatt of panels differs from it by{" "}
              {YIELD.mean_absolute_error_percent}% on average, and by{" "}
              {YIELD.largest_absolute_error_percent}% at most. The places and the rules were{" "}
              <TextLink href={docUrl("docs/PROTOCOL.md")}>written down</TextLink> before the test.
              It compares two models. Nothing here was checked against a real solar system yet.
            </>
          }
        >
          <AccuracyTable />
          <p className="mt-3 text-sm text-quiet">Energy in kWh per kilowatt of panels and year.</p>
        </Section>

        <Section id="limits" title="What it cannot know">
          <ul className="max-w-3xl space-y-3 leading-7">
            {LIMITS.map((limit) => (
              <li key={limit} className="border-l-2 border-line pl-4">
                {limit}
              </li>
            ))}
          </ul>
        </Section>
      </div>
    </main>
  );
}
