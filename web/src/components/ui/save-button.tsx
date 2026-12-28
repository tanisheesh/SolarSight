"use client";

import { Download } from "lucide-react";
import { type OutputFile, save } from "@/lib/files";

/** A small download button. It names the file, so that two on one page can be told apart. */
export function SaveButton({ file }: { file: OutputFile }) {
  return (
    <button
      type="button"
      onClick={() => save(file)}
      aria-label={`Download ${file.name}`}
      className="inline-flex min-h-11 items-center gap-1.5 text-sm text-quiet underline-offset-4 hover:text-ink hover:underline print:hidden"
    >
      <Download aria-hidden="true" size={15} />
      {file.name.split(".").at(-1)?.toUpperCase()}
    </button>
  );
}
