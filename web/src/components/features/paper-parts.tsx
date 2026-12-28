import { TextLink } from "@/components/ui/text-link";

interface Author {
  name: string;
  orcid: string | null;
}

export function AuthorList({ authors }: { authors: readonly Author[] }) {
  return (
    <ul className="mt-4 flex flex-wrap gap-x-5 gap-y-1 text-quiet">
      {authors.map(({ name, orcid }) => (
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
  );
}

export function CiteSection({ bibtex }: { bibtex: string }) {
  return (
    <section className="mt-12 max-w-2xl">
      <h2 className="text-lg font-semibold">Cite the paper</h2>
      <pre
        tabIndex={0}
        aria-label="BibTeX entry"
        className="mt-3 overflow-x-auto rounded-md border border-line bg-panel p-4 text-[13px] leading-6"
      >
        {bibtex}
      </pre>
    </section>
  );
}
