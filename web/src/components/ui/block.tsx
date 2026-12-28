import type { ReactNode } from "react";

interface BlockProps {
  title: string;
  /** For example a download button, at the end of the title line. */
  action?: ReactNode;
  children: ReactNode;
}

/** One part of a workspace view. */
export function Block({ title, action, children }: BlockProps) {
  return (
    <section className="min-w-0 break-inside-avoid">
      <div className="mb-3 flex min-h-11 flex-wrap items-center justify-between gap-x-4 gap-y-1">
        <h3 className="text-lg font-semibold tracking-tight">{title}</h3>
        {action}
      </div>
      {children}
    </section>
  );
}

/** The title of a view, with a line that says what it is for. */
export function ViewIntro({ title, children }: { title: string; children: ReactNode }) {
  return (
    <div className="mb-8">
      <h2 className="text-2xl font-semibold tracking-tight">{title}</h2>
      <p className="mt-1 max-w-3xl leading-7 text-quiet">{children}</p>
    </div>
  );
}
