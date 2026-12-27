import type { Metadata } from "next";
import { ButtonLink } from "@/components/ui/button-link";
import { MessagePage } from "@/components/ui/message-page";

export const metadata: Metadata = {
  title: "Page not found",
  description: "This page does not exist.",
  robots: { index: false, follow: true },
};

export default function NotFound() {
  return (
    <MessagePage
      label="404"
      title="This page does not exist"
      text="The link may be old or mistyped. The home page has the map and the results."
    >
      <ButtonLink href="/">Go to the home page</ButtonLink>
      <ButtonLink href="/api/health" variant="secondary">
        System status
      </ButtonLink>
    </MessagePage>
  );
}
