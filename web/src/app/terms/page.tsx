import type { Metadata } from "next";
import { LegalPage } from "@/components/ui/legal-page";
import { TextLink } from "@/components/ui/text-link";
import { CONTACT_EMAIL, docUrl, REPO_URL } from "@/lib/site";

export const metadata: Metadata = {
  title: "Terms of Use",
  description:
    "Terms for SolarSight: fair use of the free service, estimates that do not replace a site survey, the licences of the code and the data, and no warranty.",
  alternates: { canonical: "/terms" },
};

const SECTIONS = [
  {
    heading: "Use of the service",
    body: "The service is free. Use it lawfully, do not disrupt it, and do not try to get around its limits. For many or large areas, run the open source tool with your own Google Earth Engine project.",
  },
  {
    heading: "Estimates, not advice",
    body: "All numbers are estimates from satellite and map data. They are not an offer, a site survey or financial advice. Ask an installer before you spend money.",
  },
  {
    heading: "Licence of the code",
    body: (
      <>
        The source code is at <TextLink href={REPO_URL}>github.com/tanisheesh/SolarSight</TextLink>{" "}
        under the{" "}
        <TextLink href={docUrl("LICENSE")}>GNU General Public License, version 3</TextLink>{" "}
        (GPL-3.0).
      </>
    ),
  },
  {
    heading: "Licences of the data",
    body: (
      <>
        Building outlines are © OpenStreetMap contributors under the{" "}
        <TextLink href="https://opendatacommons.org/licenses/odbl/">Open Database License</TextLink>
        , and from Google Open Buildings (CC BY 4.0 or ODbL). Files that you download contain them,
        so name both sources when you share the files. The cloud layer contains modified Copernicus
        Sentinel data. Sunlight data are from the NASA POWER project.
      </>
    ),
  },
  {
    heading: "No warranty",
    body: "The website and the tool are provided as they are, without warranty of any kind.",
  },
  {
    heading: "Contact",
    body: (
      <>
        Send questions about these terms to{" "}
        <TextLink href={`mailto:${CONTACT_EMAIL}`}>{CONTACT_EMAIL}</TextLink>.
      </>
    ),
  },
];

export default function TermsPage() {
  return <LegalPage title="Terms of Use" sections={SECTIONS} />;
}
