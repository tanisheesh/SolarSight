import { Sun } from "lucide-react";
import Link from "next/link";
import { REPO_URL, SITE_NAME } from "@/lib/site";

const LINK = "inline-flex min-h-10 items-center text-quiet transition-colors hover:text-ink";

export function SiteHeader() {
  return (
    <header className="border-b border-line print:hidden">
      <div className="mx-auto flex max-w-(--frame) items-center justify-between gap-4 px-5 py-2">
        <Link href="/" className="inline-flex min-h-10 items-center gap-2 font-semibold">
          <Sun aria-hidden="true" size={20} strokeWidth={1.75} className="text-accent" />
          {SITE_NAME}
        </Link>
        <nav aria-label="Main" className="flex items-center gap-4 text-sm sm:gap-6">
          <Link href="/app" className={`${LINK} font-medium text-ink`}>
            Open the tool
          </Link>
          <Link href="/#method" className={`${LINK} max-sm:hidden`}>
            Method
          </Link>
          <Link href="/#accuracy" className={`${LINK} max-sm:hidden`}>
            Accuracy
          </Link>
          <Link href="/paper" className={LINK}>
            Paper
          </Link>
          <a href={REPO_URL} className={`${LINK} max-sm:hidden`}>
            GitHub
          </a>
        </nav>
      </div>
    </header>
  );
}
