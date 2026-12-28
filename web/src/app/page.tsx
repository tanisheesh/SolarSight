import type { Metadata } from "next";
import { AccuracyTable } from "@/components/features/accuracy";
import { ProjectPosts } from "@/components/features/project-posts";
import { ToolPicture } from "@/components/features/tool-picture";
import { ButtonLink } from "@/components/ui/button-link";
import { JsonLd } from "@/components/ui/json-ld";
import { Section } from "@/components/ui/section";
import { TextLink } from "@/components/ui/text-link";
import { type View, VIEWS } from "@/lib/views";
import { YIELD } from "@/data/study";
import { DESCRIPTION, docUrl, TAGLINE } from "@/lib/site";
import { homeJsonLd } from "@/lib/structured-data";

export const metadata: Metadata = {
  description: DESCRIPTION,
  alternates: { canonical: "/" },
};

const USE = [
  {
    title: "Choose an area",
    text: "Search for a place or type its coordinates, and set the size: up to 1 km² of roofs or 100 km² of open land.",
  },
  {
    title: "Wait a few seconds",
    text: "Buildings, heights, sunlight and satellite views come from open sources. An area takes 10 to 40 seconds.",
  },
  {
    title: "Compare and decide",
    text: "Filter the roofs, set your own prices, plan a budget, and send a link that opens the same area.",
  },
] as const;

const VIEW_TEXTS: readonly (readonly [View, string])[] = [
  ["map", "Each roof coloured by energy, shade, height, clouds and more."],
  ["roofs", "Search, filter and sort the list, and put four roofs side by side."],
  ["shade", "Which building stands in the light, from where, and in which months."],
  ["charts", "How the roofs are spread, and statistics of every number."],
  ["sunlight", "Sunlight, heat and clouds by month, and every year since 2001."],
  ["budget", "Cost, payback and balance, and the roofs that fit into your budget."],
  ["land", "How much ground is free and not steep, and what a solar park would make."],
  ["check", "Your own measurements next to the estimates."],
  ["report", "All files one by one or as a ZIP, and a report to print."],
];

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
      <p className="mt-4 max-w-2xl text-lg leading-8 text-quiet">
        SolarSight finds every roof in a neighbourhood, estimates the energy that solar panels on it
        would make, and ranks them. Free, without an account, for almost any place on Earth.
      </p>
      <div className="mt-7 mb-10 flex flex-wrap gap-3">
        <ButtonLink href="/app">Open the tool</ButtonLink>
        <ButtonLink href="#method" variant="secondary">
          How it works
        </ButtonLink>
      </div>
      <ToolPicture />
      <p className="mt-3 text-sm text-quiet">
        Kattankulathur near Chennai, 438 roofs. The tool opens with this area.
      </p>

      <div className="mt-20">
        <Section id="use" title="From a place to a plan">
          <ol className="grid gap-x-10 gap-y-8 sm:grid-cols-3">
            {USE.map(({ title, text }, index) => (
              <li key={title}>
                <p className="text-sm text-quiet tabular-nums">Step {index + 1}</p>
                <h3 className="mt-1 font-semibold">{title}</h3>
                <p className="mt-1 leading-7 text-quiet">{text}</p>
              </li>
            ))}
          </ol>
        </Section>

        <Section
          id="views"
          title="What you can look at"
          intro="Every view has its own data to download, as CSV, Excel, GeoJSON, KML, an image or a printed report."
        >
          <ul className="border-t border-line sm:columns-2 sm:gap-x-12">
            {VIEW_TEXTS.map(([view, text]) => (
              <li key={view} className="break-inside-avoid border-b border-line py-3 leading-7">
                <a
                  href={`/app#${view}`}
                  className="font-semibold underline-offset-4 hover:underline"
                >
                  {VIEWS[view]}
                </a>
                <p className="text-quiet">{text}</p>
              </li>
            ))}
          </ul>
        </Section>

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

        <ProjectPosts />
      </div>
    </main>
  );
}
