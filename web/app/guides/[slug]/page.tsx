import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { Section } from "@/components/Section";
import { Sheet } from "@/components/Sheet";
import { config, open } from "@/lib/config";
import { formatDate, getGuide, listGuides, renderGuide } from "@/lib/guides";
import { GUIDES_LEGAL_LINKS, GUIDES_LEGAL_NOTE, GUIDES_NAV } from "../nav";
import s from "../guides.module.css";

/* Cache Components needs at least one param; a guide-less repo still builds, and the placeholder 404s. */
export function generateStaticParams() {
  const all = listGuides().map((g) => ({ slug: g.slug }));
  return all.length ? all : [{ slug: "none" }];
}

export async function generateMetadata({ params }: PageProps<"/guides/[slug]">): Promise<Metadata> {
  const { slug } = await params;
  const g = getGuide(slug);
  if (!g) return { title: "Stip: page not found", robots: { index: false } };
  const url = `/guides/${g.slug}`;
  return {
    title: `${g.title} | Stip`,
    description: g.description,
    alternates: config.siteUrl ? { canonical: url } : undefined,
    openGraph: {
      title: g.title,
      description: g.description,
      type: "article",
      url: config.siteUrl ? url : undefined,
      publishedTime: g.date,
      modifiedTime: g.updated,
    },
  };
}

export default async function GuidePage({ params }: PageProps<"/guides/[slug]">) {
  const { slug } = await params;
  const g = getGuide(slug);
  if (!g) notFound();
  const jsonLd = {
    "@context": "https://schema.org",
    "@type": "Article",
    headline: g.title,
    description: g.description,
    datePublished: g.date,
    dateModified: g.updated,
    publisher: { "@type": "Organization", name: "Stip" },
    ...(config.siteUrl ? { mainEntityOfPage: `${config.siteUrl}/guides/${g.slug}` } : {}),
  };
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
      <article>
        <Section id="top" label="Guide" labelledBy="h-top" hero>
          <p className="t-label">
            <Link href="/guides">Guides</Link> ·{" "}
            <time dateTime={g.date}>{formatDate(g.date)}</time>
            {g.updated !== g.date ? (
              <>
                {" "}
                · updated <time dateTime={g.updated}>{formatDate(g.updated)}</time>
              </>
            ) : null}
          </p>
          <h1 className={`t-display ${s.title}`} id="h-top">
            {g.title}
          </h1>
          <p className="lede">{g.description}</p>
        </Section>
        <Section id="guide" label="Guide" labelledBy="h-top">
          <div className={s.prose} dangerouslySetInnerHTML={{ __html: renderGuide(g.markdown) }} />
          {open ? null : <p className={`t-small ${s.soon}`}>Stip opens in early November.</p>}
          <p className={`t-small ${s.back}`}>
            <Link href="/guides">All guides</Link>
          </p>
        </Section>
      </article>
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: JSON.stringify(jsonLd).replace(/</g, "\\u003c") }}
      />
    </Sheet>
  );
}
