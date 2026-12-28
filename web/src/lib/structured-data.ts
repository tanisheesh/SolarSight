import { PAPER, PAPER_DOI_URL } from "@/data/paper";
import { VIDEO } from "@/data/posts";
import { PREPRINT, PREPRINT_DOI_URL } from "@/data/preprint";
import { CODE_DOI_URL, DESCRIPTION, REPO_URL, SITE_NAME, SITE_URL, VERSION } from "@/lib/site";

const AUTHOR_ID = "https://tanisheesh.in/#person";

const AUTHOR = {
  "@type": "Person",
  "@id": AUTHOR_ID,
  name: "Tanish Poddar",
  url: "https://tanisheesh.in",
  sameAs: [
    "https://github.com/tanisheesh",
    "https://linkedin.com/in/tanisheesh",
    "https://orcid.org/0009-0008-3809-4192",
  ],
};

function person({ name, orcid }: { name: string; orcid: string | null }) {
  if (name === AUTHOR.name) return AUTHOR;
  return { "@type": "Person", name, ...(orcid && { sameAs: [orcid] }) };
}

export const paperJsonLd = {
  "@context": "https://schema.org",
  "@type": "ScholarlyArticle",
  headline: PAPER.title,
  datePublished: PAPER.published,
  identifier: PAPER_DOI_URL,
  sameAs: PAPER_DOI_URL,
  url: `${SITE_URL}/paper`,
  isPartOf: {
    "@type": "PublicationIssue",
    issueNumber: PAPER.issue,
    isPartOf: {
      "@type": ["PublicationVolume", "Periodical"],
      name: PAPER.journal,
      volumeNumber: PAPER.volume,
      issn: PAPER.issn,
    },
  },
  author: PAPER.authors.map(person),
};

export const preprintJsonLd = {
  "@context": "https://schema.org",
  "@type": "ScholarlyArticle",
  headline: PREPRINT.title,
  datePublished: PREPRINT.published,
  creativeWorkStatus: "Preprint",
  identifier: PREPRINT_DOI_URL,
  sameAs: PREPRINT_DOI_URL,
  url: `${SITE_URL}/preprint`,
  license: "https://creativecommons.org/licenses/by/4.0/",
  citation: PAPER_DOI_URL,
  author: PREPRINT.authors.map(person),
};

export const homeJsonLd = {
  "@context": "https://schema.org",
  "@graph": [
    {
      "@type": "WebSite",
      "@id": `${SITE_URL}/#website`,
      url: SITE_URL,
      name: SITE_NAME,
      description: DESCRIPTION,
      inLanguage: "en",
      publisher: { "@id": AUTHOR_ID },
    },
    {
      "@type": "WebApplication",
      "@id": `${SITE_URL}/#app`,
      name: SITE_NAME,
      url: `${SITE_URL}/app`,
      description: DESCRIPTION,
      applicationCategory: "UtilitiesApplication",
      operatingSystem: "Any",
      browserRequirements: "Requires JavaScript",
      softwareVersion: VERSION,
      isAccessibleForFree: true,
      offers: { "@type": "Offer", price: "0", priceCurrency: "INR" },
      license: "https://www.gnu.org/licenses/gpl-3.0.html",
      sameAs: REPO_URL,
      citation: PAPER_DOI_URL,
      author: { "@id": AUTHOR_ID },
    },
    {
      "@type": "SoftwareSourceCode",
      "@id": `${SITE_URL}/#code`,
      name: SITE_NAME,
      description: DESCRIPTION,
      codeRepository: REPO_URL,
      identifier: CODE_DOI_URL,
      programmingLanguage: ["Python", "TypeScript"],
      license: "https://www.gnu.org/licenses/gpl-3.0.html",
      targetProduct: { "@id": `${SITE_URL}/#app` },
      citation: PAPER_DOI_URL,
      author: { "@id": AUTHOR_ID },
    },
    {
      "@type": "VideoObject",
      name: VIDEO.title,
      description: VIDEO.description,
      uploadDate: VIDEO.published,
      duration: VIDEO.duration,
      contentUrl: `${SITE_URL}${VIDEO.src}`,
      thumbnailUrl: `${SITE_URL}${VIDEO.poster}`,
    },
    AUTHOR,
  ],
};
