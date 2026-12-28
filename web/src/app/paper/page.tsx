import type { Metadata } from "next";
import { ButtonLink } from "@/components/ui/button-link";
import { JsonLd } from "@/components/ui/json-ld";
import { TextLink } from "@/components/ui/text-link";
import { PAPER, PAPER_AUTHORS, PAPER_BIBTEX, PAPER_DOI_URL } from "@/data/paper";
import { CODE_DOI, CODE_DOI_URL, docUrl } from "@/lib/site";
import { paperJsonLd } from "@/lib/structured-data";

// Next.js can repeat a tag only through a list, which Google Scholar needs for the authors.
export const metadata: Metadata = {
  title: "Paper in ISJEM",
  description:
    "The SolarSight paper in ISJEM, October 2026: rooftop solar mapping with Sentinel-2 and OpenStreetMap. DOI, citation, and how the software grew since then.",
  alternates: { canonical: "/paper" },
  other: {
    citation_title: PAPER.title,
    citation_author: PAPER_AUTHORS,
    citation_publication_date: "2026/10",
    citation_journal_title: PAPER.journal,
    citation_volume: PAPER.volume,
    citation_issue: PAPER.issue,
    citation_issn: PAPER.issn,
    citation_doi: PAPER.doi,
  },
};

export default function PaperPage() {
  return (
    <main id="main" className="mx-auto w-full max-w-6xl flex-1 px-5 py-14">
      <JsonLd data={paperJsonLd} />
      <h1 className="max-w-3xl text-3xl leading-tight font-semibold tracking-tight">
        {PAPER.title}
      </h1>
      <ul className="mt-4 flex flex-wrap gap-x-5 gap-y-1 text-quiet">
        {PAPER.authors.map(({ name, orcid }) => (
          <li key={name}>
            {name}
            {orcid && (
              <>
                {" "}
                (<TextLink href={orcid}>ORCID</TextLink>)
              </>
            )}
          </li>
        ))}
      </ul>
      <p className="mt-1 text-quiet">
        {PAPER.journal} ({PAPER.shortJournal}), volume {PAPER.volume}, issue {PAPER.issue},{" "}
        <time dateTime={PAPER.published}>October 2026</time>
      </p>
      <div className="mt-8">
        <ButtonLink href={PAPER_DOI_URL}>Read it at DOI {PAPER.doi}</ButtonLink>
      </div>
      <section className="mt-12 max-w-2xl">
        <h2 className="text-lg font-semibold">What it is about</h2>
        <p className="mt-2 leading-7 text-quiet">
          The paper describes how open satellite images and map data can rate the solar potential of
          single buildings. It combines a year of cloud-masked Sentinel-2 images with building
          outlines from OpenStreetMap into one score per roof, and applies it to a campus area in
          Kattankulathur, near Chennai.
        </p>
      </section>
      <section className="mt-12 max-w-2xl">
        <h2 className="text-lg font-semibold">What came after it</h2>
        <p className="mt-2 leading-7 text-quiet">
          The paper names shade, weather data, costs and payback as future work. This version of the
          software adds them: hourly sunlight from NASA, shade from the heights of the buildings
          around, a second source of outlines, and a money model. Its energy model is new, so the
          numbers on this website are not those of the paper. The score of the paper is still here,
          as the map layer “Published score”.
        </p>
        <p className="mt-4 leading-7 text-quiet">
          The <TextLink href={docUrl("docs/RESULTS.md")}>results</TextLink> of the new version have
          their own <TextLink href={docUrl("docs/PROTOCOL.md")}>protocol</TextLink>. The code is
          archived at DOI <TextLink href={CODE_DOI_URL}>{CODE_DOI}</TextLink>.
        </p>
      </section>
      <section className="mt-12 max-w-2xl">
        <h2 className="text-lg font-semibold">Cite the paper</h2>
        <pre
          tabIndex={0}
          aria-label="BibTeX entry"
          className="mt-3 overflow-x-auto rounded-md border border-line bg-panel p-4 text-[13px] leading-6"
        >
          {PAPER_BIBTEX}
        </pre>
      </section>
    </main>
  );
}
