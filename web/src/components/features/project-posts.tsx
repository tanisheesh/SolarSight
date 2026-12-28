import { Section } from "@/components/ui/section";
import { TextLink } from "@/components/ui/text-link";
import { POSTS, VIDEO } from "@/data/posts";

export function ProjectPosts() {
  return (
    <>
      <Section id="video" title={VIDEO.title} intro={VIDEO.description}>
        <video
          controls
          playsInline
          preload="none"
          poster={VIDEO.poster}
          aria-labelledby="video"
          className="aspect-video w-full max-w-4xl rounded-md border border-line"
        >
          <source src={VIDEO.src} type="video/mp4" />
        </video>
      </Section>
      <Section id="posts" title="Posts about this project">
        <ul className="flex flex-wrap gap-x-6 gap-y-3">
          {POSTS.map(({ site, href }) => (
            <li key={site}>
              <TextLink href={href}>Read it on {site}</TextLink>
            </li>
          ))}
        </ul>
      </Section>
    </>
  );
}
