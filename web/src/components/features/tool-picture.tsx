import { getImageProps } from "next/image";
import dark from "../../../public/workspace-dark.png";
import light from "../../../public/workspace-light.png";

const COMMON = {
  alt: "The workspace of SolarSight: a map with roofs in colours from light to dark orange, and beside it the energy, cost and payback of the whole area.",
  sizes: "(min-width: 72rem) 70rem, 95vw",
  priority: true,
} as const;

/** A picture of the workspace in the colours that the visitor prefers. */
export function ToolPicture() {
  const { props: night } = getImageProps({ ...COMMON, src: dark });
  const { props: day } = getImageProps({ ...COMMON, src: light });
  return (
    <a href="/app" className="block overflow-hidden rounded-md border border-line">
      <picture>
        <source media="(prefers-color-scheme: dark)" srcSet={night.srcSet} sizes={night.sizes} />
        <img {...day} alt={COMMON.alt} className="h-auto w-full" />
      </picture>
    </a>
  );
}
