export const PAPER = {
  title:
    "SolarSight- Solar Energy Potential Mapping using Satellite Imagery and Geospatial Analysis",
  authors: [
    { name: "Palak Maurya", orcid: "https://orcid.org/0009-0000-7733-2490" },
    { name: "Tanish Poddar", orcid: "https://orcid.org/0009-0008-3809-4192" },
    { name: "Vijayakumaran C", orcid: null },
  ],
  journal: "International Scientific Journal of Engineering and Management",
  shortJournal: "ISJEM",
  volume: "05",
  issue: "10",
  issn: "2583-6129",
  doi: "10.55041/ISJEM08720",
  published: "2026-10",
} as const;

export const PAPER_AUTHORS = PAPER.authors.map(({ name }) => name);
export const PAPER_DOI_URL = `https://doi.org/${PAPER.doi}`;

export const PAPER_BIBTEX = `@article{solarsight_isjem_2026,
  author  = {Maurya, Palak and Poddar, Tanish and {Vijayakumaran C}},
  title   = {${PAPER.title}},
  journal = {${PAPER.journal}},
  volume  = {${PAPER.volume}},
  number  = {${PAPER.issue}},
  year    = {2026},
  month   = oct,
  issn    = {${PAPER.issn}},
  doi     = {${PAPER.doi}},
  url     = {${PAPER_DOI_URL}}
}`;
