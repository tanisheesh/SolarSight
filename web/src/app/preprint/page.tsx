import type { Metadata } from "next";
import { AuthorList, CiteSection } from "@/components/features/paper-parts";
import { ButtonLink } from "@/components/ui/button-link";
import { JsonLd } from "@/components/ui/json-ld";
import { TextLink } from "@/components/ui/text-link";
import { PREPRINT, PREPRINT_AUTHORS, PREPRINT_BIBTEX, PREPRINT_DOI_URL } from "@/data/preprint";
import { AREA_RESULTS, YIELD } from "@/data/study";
import { docUrl, SITE_URL } from "@/lib/site";
import { preprintJsonLd } from "@/lib/structured-data";

// Google Scholar reads one paper per page, and only accepts a PDF from the same folder as the page.
export const metadata: Metadata = {
  title: "Preprint on ranking rooftops",
  description:
    "Preprint by Tanish Poddar and Palak Maurya, December 2026: ranking the rooftops of a neighbourhood by solar energy from open data, and five checks. With DOI.",
  alternates: { canonical: "/preprint" },
  other: {
    citation_title: PREPRINT.title,
    citation_author: PREPRINT_AUTHORS,
    citation_publication_date: PREPRINT.published.replaceAll("-", "/"),
    citation_doi: PREPRINT.doi,
    citation_pdf_url: `${SITE_URL}${PREPRINT.pdf}`,
  },
};

export default function PreprintPage() {
  return (
    <main id="main" className="mx-auto w-full max-w-6xl flex-1 px-5 py-14">
      <JsonLd data={preprintJsonLd} />
      <h1 className="max-w-3xl text-3xl leading-tight font-semibold tracking-tight">
        {PREPRINT.title}
      </h1>
      <AuthorList authors={PREPRINT.authors} />
      <p className="mt-1 text-quiet">
        Preprint, <time dateTime={PREPRINT.published}>28 December 2026</time>
      </p>
      <div className="mt-8 flex flex-wrap gap-3">
        <ButtonLink href={PREPRINT.pdf}>Read the PDF</ButtonLink>
        <ButtonLink href={PREPRINT_DOI_URL} variant="secondary">
          DOI {PREPRINT.doi}
        </ButtonLink>
      </div>
      <section className="mt-12 max-w-2xl">
        <h2 className="text-lg font-semibold">What it is about</h2>
        <p className="mt-2 leading-7 text-quiet">
          The preprint describes how SolarSight estimates the yearly energy of every roof in an area
          from open data, and checks five of its steps. The energy of one kilowatt of panels differs
          from the Global Solar Atlas by {YIELD.mean_absolute_error_percent}% on average over{" "}
          {YIELD.places.length} places. In {AREA_RESULTS.length} Indian neighbourhoods, two open
          building maps had to be aligned before they could be joined. The part of a roof that is
          free for panels matters more than any other assumption that was tested.
        </p>
        <p className="mt-4 leading-7 text-quiet">
          All comparisons are between models and data sets. None uses measurements from real solar
          systems.
        </p>
      </section>
      <section className="mt-12 max-w-2xl">
        <h2 className="text-lg font-semibold">What it builds on</h2>
        <p className="mt-2 leading-7 text-quiet">
          It continues the <TextLink href="/paper">paper in ISJEM</TextLink> from October 2026. All
          tables are in the <TextLink href={docUrl("docs/RESULTS.md")}>results</TextLink>, and the
          questions were set in a <TextLink href={docUrl("docs/PROTOCOL.md")}>protocol</TextLink>.
        </p>
      </section>
      <CiteSection bibtex={PREPRINT_BIBTEX} />
    </main>
  );
}
