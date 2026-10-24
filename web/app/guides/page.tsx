import type { Metadata } from "next";
import Link from "next/link";
import { Section } from "@/components/Section";
import { Sheet } from "@/components/Sheet";
import { config, open } from "@/lib/config";
import { formatDate, listGuides } from "@/lib/guides";
import { GUIDES_LEGAL_LINKS, GUIDES_LEGAL_NOTE, GUIDES_NAV } from "./nav";
import s from "./guides.module.css";

const TITLE = "Guides for appraisers: UAD 3.6 and revision requests";
const DESCRIPTION =
  "Plain guides for US residential appraisers on UAD 3.6, revision requests and short, factual replies that leave the value alone.";

export const metadata: Metadata = {
  title: `${TITLE} | Stip`,
  description: DESCRIPTION,
  alternates: config.siteUrl ? { canonical: "/guides" } : undefined,
  openGraph: { title: TITLE, description: DESCRIPTION, type: "website", url: config.siteUrl ? "/guides" : undefined },
};

export default function GuidesIndex() {
  const guides = listGuides();
  return (
    <Sheet
      homeHref="/"
      formLine="Guides for US residential appraisers"
      navLabel="Site"
      nav={GUIDES_NAV}
      draftHref="/#draft"
      legalNote={GUIDES_LEGAL_NOTE}
      legalLinks={GUIDES_LEGAL_LINKS}
    >
      <Section id="top" label="Guides" labelledBy="h-top" hero>
        <p className="t-label">Guides · UAD 3.6 and revision requests</p>
        <h1 className="t-display" id="h-top">
          Guides
        </h1>
        <p className="lede">
          Short, sourced notes on UAD 3.6 and on answering revision requests. They cover reporting and wording, never
          value.
        </p>
      </Section>
      <Section id="list" label="All guides" labelledBy="h-list">
        <h2 className="vh" id="h-list">
          All guides
        </h2>
        {guides.length ? (
          <ul className={s.list}>
            {guides.map((g) => (
              <li key={g.slug}>
                <h3 className="t-h3">
                  <Link href={`/guides/${g.slug}`}>{g.title}</Link>
                </h3>
                <p className={s.blurb}>{g.description}</p>
                <p className="t-small">
                  <time dateTime={g.date}>{formatDate(g.date)}</time>
                </p>
              </li>
            ))}
          </ul>
        ) : (
          <p className="measure">The first guides are on their way.</p>
        )}
        {open ? null : <p className={`t-small ${s.soon}`}>Stip opens in early November.</p>}
      </Section>
    </Sheet>
  );
}
