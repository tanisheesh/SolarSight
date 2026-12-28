import type { Metadata } from "next";
import { Workspace } from "@/components/features/workspace/workspace";

export const metadata: Metadata = {
  title: "Workspace: analyse the roofs of an area",
  description:
    "Analyse the solar energy of all roofs in an area: map, ranking, shade, charts, budget, open land and report. Every part can be downloaded. No account needed.",
  alternates: { canonical: "/app" },
};

export default function WorkspacePage() {
  return (
    <main id="main" data-wide className="mx-auto w-full max-w-(--frame) flex-1 px-5 py-6 print:p-0">
      <h1 className="sr-only">SolarSight workspace</h1>
      <Workspace />
    </main>
  );
}
