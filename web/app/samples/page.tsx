import type { Metadata } from "next";
import { ButtonLink } from "@/components/Button";
import { Checks } from "@/components/Checks";
import {
  GridClosing,
  GridHead,
  GridMeta,
  GridOpening,
  GridRow,
  GridSummary,
  GridValue,
  Inset,
  SignatureStrip,
} from "@/components/ConditionGrid";
import { Section } from "@/components/Section";
import { Sheet } from "@/components/Sheet";
import { config, open } from "@/lib/config";
import { SAMPLES, SAMPLE_INTRO, type Sample } from "./samples";
import s from "./page.module.css";

export const metadata: Metadata = {
  title: "Stip: five sample replies",
  description:
    "Five invented revision requests and the replies Stip drafts from the appraiser's notes: comp selection, adjustment support, typos, consider-these-comps and UAD 3.6 field conditions.",
  openGraph: {
    title: "Stip: five sample replies",
    description: "Five invented revision requests, with the appraiser's notes and the drafted reply.",
    type: "website",
    url: config.siteUrl ? "/samples" : undefined,
  },
};

function SampleSection({ x }: { x: Sample }) {
  const h = `h-${x.id}`;
  return (
    <Section id={x.id} label={x.label} labelledBy={h} flush>
      <Inset>
        <p className="t-label">{x.eyebrow}</p>
        <h2 className="t-h2" id={h}>
          {x.title}
        </h2>
        <p className="measure">{SAMPLE_INTRO}</p>
      </Inset>
      <GridMeta meta={x.meta} />
      {x.srcJob ? <p className={s.srcJob}>{x.srcJob}</p> : null}
      <div className={s.inbox}>
        <div>
          <span className="t-label">The revision request, as received</span>
          <pre className={s.received}>{x.received}</pre>
        </div>
        <div>
          <span className="t-label">The appraiser&apos;s notes, as typed</span>
          <ul className={s.notes}>
            {x.notes.map((n) => (
              <li key={n}>{n}</li>
            ))}
          </ul>
        </div>
      </div>
      <GridOpening>{x.opening}</GridOpening>
      <GridHead />
      {x.rows.map((r) => (
        <GridRow key={r.n} n={r.n} condition={r.condition} group={r.group}>
          {r.response}
        </GridRow>
      ))}
      {x.closing ? <GridClosing label="Closing, from your notes">{x.closing}</GridClosing> : null}
      <GridValue />
      <GridSummary s={x.summary} />
      <SignatureStrip />
      <Inset>
        <h3 className="t-h3">What the draft did not do</h3>
        <Checks items={x.didNot.map((t) => ({ never: true, text: t }))} />
      </Inset>
    </Section>
  );
}

export default function Samples() {
  return (
    <Sheet
      homeHref="/"
      formLine="Revision response desk · five sample replies"
      fileNo="SAMPLE"
      navLabel="Site"
      nav={[
        { href: "/", label: "Home" },
        { href: "/#how", label: "How it works" },
        { href: "/#boundary", label: "Boundary" },
        { href: "/#price", label: "Price" },
        { href: "/#privacy", label: "Privacy" },
      ]}
      draftHref="/#draft"
      footerLeft="Stip Form ST-1 · Samples · October 2026"
      legalNote="Not affiliated with Fannie Mae, Freddie Mac, The Appraisal Foundation or any AMC. All samples are invented and are not from real assignments."
    >
      <Section id="top" label="Samples" labelledBy="h-top" hero>
        <p className="t-label">Five samples · every request, address, company and number is invented</p>
        <h1 className="t-display" id="h-top">
          Five revision requests, and the replies Stip drafted.
        </h1>
        <p className="lede">
          Each sample shows the request as it arrived, the appraiser&apos;s own notes, and the drafted reply, item by
          item. Every fact in a draft comes from the request or the notes. Gaps are flagged for the appraiser and the
          value box stays hatched.
        </p>
        <nav className={s.jump} aria-label="Samples">
          {SAMPLES.map((x) => (
            <a key={x.id} href={`#${x.id}`}>
              {x.jump}
            </a>
          ))}
        </nav>
      </Section>

      {SAMPLES.map((x) => (
        <SampleSection key={x.id} x={x} />
      ))}

      {open ? (
        <Section id="next" label="Your turn" labelledBy="h-next">
          <h2 className="t-h2" id="h-next">
            Send one of yours. The first draft is free.
          </h2>
          <p className="measure">
            Paste or forward a revision request with the borrower name, subject address and loan number removed, plus a
            few lines of notes. The draft comes back the same business day if it arrives by 2 pm US Central. Each draft is
            written with Claude, an AI model, and checked line by line against your request and notes before it reaches you.
          </p>
          <div className="ctas">
            <ButtonLink href="/#draft">Get a free draft</ButtonLink>
            <ButtonLink href="/#price" variant="secondary">
              See the price
            </ButtonLink>
          </div>
        </Section>
      ) : (
        <Section id="next" label="Opening soon" labelledBy="h-next">
          <h2 className="t-h2" id="h-next">
            Stip opens in early November.
          </h2>
          <p className="measure">
            Stip isn&apos;t taking requests yet. When it opens, you paste or forward a revision request with the
            borrower name, subject address and loan number removed, plus a few lines of notes, and the first draft is
            free. Each draft is written with Claude, an AI model, and checked line by line against your request and notes before it
            reaches you.
          </p>
          <div className="ctas">
            <ButtonLink href="/#how">How it works</ButtonLink>
            <ButtonLink href="/#price" variant="secondary">
              See the price
            </ButtonLink>
          </div>
        </Section>
      )}
    </Sheet>
  );
}
