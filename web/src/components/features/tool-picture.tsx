const WIDTHS = [640, 1120, 1920];

// The image service of Next.js does not answer when Vercel hosts the site and the API as two
// services, so the sizes are ready-made files.
function sources(mode: "light" | "dark"): string {
  return WIDTHS.map((width) => `/workspace-${mode}-${width}.webp ${width}w`).join(", ");
}

/** A picture of the workspace in the colours that the visitor prefers. */
export function ToolPicture() {
  return (
    <a href="/app" className="block overflow-hidden rounded-md border border-line">
      <picture>
        <source
          media="(prefers-color-scheme: dark)"
          srcSet={sources("dark")}
          sizes="(min-width: 72rem) 70rem, 95vw"
        />
        <img
          src="/workspace-light-1120.webp"
          srcSet={sources("light")}
          sizes="(min-width: 72rem) 70rem, 95vw"
          width={1920}
          height={1200}
          fetchPriority="high"
          alt="The workspace of SolarSight: a map with roofs in colours from light to dark orange, and beside it the energy, cost and payback of the whole area."
          className="h-auto w-full"
        />
      </picture>
    </a>
  );
}
