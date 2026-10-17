import type { Metadata } from "next";
import { ButtonLink } from "@/components/Button";
import { Section } from "@/components/Section";
import { Sheet } from "@/components/Sheet";

export const metadata: Metadata = {
  title: "Stip: page not found",
  robots: { index: false },
};

export default function NotFound() {
  return (
    <Sheet
      homeHref="/"
      formLine="Revision response desk · for US residential appraisers"
      fileNo="none"
      navLabel="Site"
      nav={[
        { href: "/", label: "Home" },
        { href: "/samples", label: "Samples" },
        { href: "/#price", label: "Price" },
        { href: "/#privacy", label: "Privacy" },
      ]}
      draftHref="/#draft"
      footerLeft="Stip Form ST-1 · October 2026"
      legalNote="Not affiliated with Fannie Mae, Freddie Mac, The Appraisal Foundation or any AMC."
    >
      <Section id="top" label="Not found" labelledBy="h-top" hero>
        <p className="t-label">Error 404</p>
        <h1 className="t-display" id="h-top">
          There is no page at this address.
        </h1>
        <p className="lede">The link may be old or mistyped. Everything Stip offers is on the two pages below.</p>
        <div className="ctas">
          <ButtonLink href="/">Go to the home page</ButtonLink>
          <ButtonLink href="/samples" variant="secondary">
            See five sample replies
          </ButtonLink>
        </div>
      </Section>
    </Sheet>
  );
}
