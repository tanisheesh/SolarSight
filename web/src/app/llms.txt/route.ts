import { PAPER, PAPER_AUTHORS, PAPER_DOI_URL } from "@/data/paper";
import { PREPRINT_AUTHORS, PREPRINT_DOI_URL } from "@/data/preprint";
import { AREA_RESULTS, YIELD } from "@/data/study";
import { formatEnergy, formatWhole } from "@/lib/format";
import {
  CODE_DOI,
  CODE_DOI_URL,
  CONTACT_EMAIL,
  DESCRIPTION,
  docUrl,
  REPO_URL,
  SITE_NAME,
  SITE_URL,
} from "@/lib/site";

const AREAS = AREA_RESULTS.map(
  ({ name, totals }) =>
    `- ${name}: ${formatWhole(totals.buildings)} roofs, ${formatEnergy(totals.annual_kwh)} a year`,
).join("\n");

// Keep the pages in step with sitemap.ts.
const LLMS_TXT = `# ${SITE_NAME}

> ${DESCRIPTION}

SolarSight is a website, an HTTP API and a Python command line tool. Building outlines come from OpenStreetMap and Google Open Buildings, sunlight from NASA POWER, heights from Google Open Buildings Temporal, and clouds from Sentinel-2. It is an estimate and does not replace a site survey. It has not been checked against measured solar systems.

## Main results

The energy of one kilowatt of panels differs from the Global Solar Atlas by ${YIELD.mean_absolute_error_percent}% on average over ${YIELD.places.length} places, and by ${YIELD.largest_absolute_error_percent}% at most. This compares two models.

${AREAS}

## Pages

- [Home](${SITE_URL}/): what the tool does, method, accuracy and limits
- [Workspace](${SITE_URL}/app): the tool itself, with map, ranking, shade, charts, sunlight, budget, open land, a check against measured energy, and a report
- [Paper](${SITE_URL}/paper): the paper in ISJEM and how to cite it
- [Preprint](${SITE_URL}/preprint): the preprint on the method and the checks of this version
- [API Docs](${SITE_URL}/api-docs): analyse roofs or open land with one GET request, no key needed
- [Privacy Policy](${SITE_URL}/privacy): what the website processes
- [Terms of Use](${SITE_URL}/terms): terms and licences of code and data

## Documentation

- [Results](${docUrl("docs/RESULTS.md")}): all tables of the study
- [Protocol](${docUrl("docs/PROTOCOL.md")}): questions and rules, written before the study
- [Architecture](${docUrl("docs/ARCHITECTURE.md")}): the model step by step
- [Usage](${docUrl("docs/USAGE.md")}): command line and API

## Source and author

- [Published paper](${PAPER_DOI_URL}): ${PAPER_AUTHORS.join(", ")}, ${PAPER.shortJournal}, 2026
- [Preprint](${PREPRINT_DOI_URL}): ${PREPRINT_AUTHORS.join(", ")}, Zenodo, 2026
- [GitHub repository](${REPO_URL})
- [Archived code](${CODE_DOI_URL}): DOI ${CODE_DOI}
- [Tanish Poddar](https://tanisheesh.in), ${CONTACT_EMAIL}
- [Sponsor](https://github.com/sponsors/tanisheesh)
`;

export const dynamic = "force-static";

export function GET() {
  return new Response(LLMS_TXT, {
    headers: {
      "Content-Type": "text/plain; charset=utf-8",
      "Cache-Control": "public, max-age=3600",
    },
  });
}
