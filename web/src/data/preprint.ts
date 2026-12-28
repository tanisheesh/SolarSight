import { PAPER } from "@/data/paper";

const [PALAK, TANISH] = PAPER.authors;

export const PREPRINT = {
  title:
    "Ranking the rooftops of a neighbourhood by solar energy with open data: five checks of the inputs",
  authors: [TANISH, PALAK],
  doi: "10.5281/zenodo.25716608",
  published: "2026-12-28",
  pdf: "/preprint.pdf",
} as const;

export const PREPRINT_AUTHORS = PREPRINT.authors.map(({ name }) => name);
export const PREPRINT_DOI_URL = `https://doi.org/${PREPRINT.doi}`;

export const PREPRINT_BIBTEX = `@misc{solarsight_preprint_2026,
  author    = {Poddar, Tanish and Maurya, Palak},
  title     = {${PREPRINT.title}},
  year      = {2026},
  publisher = {Zenodo},
  doi       = {${PREPRINT.doi}},
  url       = {${PREPRINT_DOI_URL}},
  note      = {Preprint}
}`;
