import type { Metadata } from "next";
import { LegalPage } from "@/components/ui/legal-page";
import { TextLink } from "@/components/ui/text-link";
import { CONTACT_EMAIL } from "@/lib/site";

export const metadata: Metadata = {
  title: "Privacy Policy",
  description:
    "SolarSight has no accounts, cookies or analytics. This page explains what happens to the area you analyse, the place you search for, and your IP address.",
  alternates: { canonical: "/privacy" },
};

const SECTIONS = [
  {
    heading: "What you send",
    body: "When you analyse an area, its corners go to our server. When you search for a place, the text goes there too. Neither is stored in a database or linked to you. The answer for an area can stay in a public cache for a day, without any sign of who asked. Files that you open or compare in the workspace stay in your browser.",
  },
  {
    heading: "Who else sees it",
    body: "Our server asks OpenStreetMap, Google Earth Engine and NASA POWER for data about the area, and OpenStreetMap for the place. When OpenStreetMap does not know the name, our server asks Photon, a search that also finds similar names. They see our server, not you.",
  },
  {
    heading: "The background map",
    body: "Your browser loads the map pictures from OpenFreeMap. It sees your IP address and which part of the map you look at, like any map service.",
  },
  {
    heading: "Your IP address",
    body: "The server keeps your IP address in memory for up to an hour, only to limit how many analyses one visitor can start. The site is hosted by Vercel, which processes technical data such as IP address, browser and time of a request to deliver and protect it.",
  },
  {
    heading: "Cookies and local storage",
    body: "This website sets no cookies and has no analytics. The API Docs page loads one script from the jsDelivr network and may keep its display settings in the local storage of your browser.",
  },
  {
    heading: "Contact",
    body: (
      <>
        For questions about your data, write to{" "}
        <TextLink href={`mailto:${CONTACT_EMAIL}`}>{CONTACT_EMAIL}</TextLink>.
      </>
    ),
  },
];

export default function PrivacyPage() {
  return <LegalPage title="Privacy Policy" sections={SECTIONS} />;
}
