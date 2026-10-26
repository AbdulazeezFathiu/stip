import Link from "next/link";
import { Box, SampleTag } from "@/components/Box";
import { ButtonLink } from "@/components/Button";
import { Checks } from "@/components/Checks";
import { IntakeForm } from "@/components/IntakeForm";
import { MailLink } from "@/components/Missing";
import { Section } from "@/components/Section";
import { Sheet } from "@/components/Sheet";
import { config, ENV_NAMES, open } from "@/lib/config";
import s from "./page.module.css";

const stripe = config.stripePaymentLink;

export default function Home() {
  return (
    <Sheet
      homeHref="#top"
      formLine="Drafted replies to AMC and lender revision requests"
      navLabel="Sections"
      nav={[
        { href: "#how", label: "How it works" },
        { href: "#price", label: "Price" },
        { href: "#faq", label: "Questions" },
      ]}
      draftHref="#draft"
      legalNote="Not affiliated with Fannie Mae, Freddie Mac, The Appraisal Foundation or any AMC."
      legalLinks={[
        { href: "/samples", label: "Sample replies" },
        { href: "/guides", label: "Guides" },
        { href: "/terms", label: "Privacy and terms" },
        ...(open ? [{ href: "/login", label: "Member sign-in" }] : []),
      ]}
    >
      <Section id="top" label="Revision requests" labelledBy="h-top" hero>
        <div className={s.heroGrid}>
          <div>
            <p className="t-label">For US residential appraisers · UAD 3.6 and 2.6</p>
            <h1 className="t-display" id="h-top">
              Stop losing evenings to revision requests.
            </h1>
            <p className="lede">
              UAD 3.6 brings new kinds of stips. Forward the AMC or lender&apos;s request with a few lines of notes, and
              get back a reply to every item, in your words, the same business day. You edit it, sign it and send it.
            </p>
            {open ? (
              <>
                <div className="ctas">
                  <ButtonLink href="#draft">Get a free draft</ButtonLink>
                </div>
                <p className={s.fine}>Your first draft is free. No card, no account. Then $29 a month.</p>
              </>
            ) : (
              <>
                <div className="ctas">
                  <ButtonLink href="/samples">See five sample replies</ButtonLink>
                </div>
                <p className={s.fine}>
                  <strong>Opening in early November.</strong> The first draft will be free, then $29 a month.
                </p>
              </>
            )}
            <p className={s.bound}>
              <strong>It never touches your value.</strong> No comps picked, no adjustments suggested. A request that
              reads like value pressure is flagged for you and left undrafted.
            </p>
          </div>

          <div className={s.demo} aria-label="A sample request and its draft reply">
            <p className={s.demoHead}>
              One request, start to finish <SampleTag />
            </p>
            <Box label="1. The request you get">
              <p className={s.typed}>
                The borrower&apos;s agent has provided the following sales, which they believe are more comparable.
                Please consider these sales and comment.
                <br />
                A) 5108 Cedar Glen Ct, closed 04/2026
              </p>
            </Box>
            <Box label="2. Your notes, in a few lines">
              <p className={s.typed}>
                Cedar Glen per MLS: fully remodeled 2025 (C2), pool, lake lot. Subject C3, no pool. Big adjustments
                for condition, pool, view. My comps 1 and 2: same subdivision, C3, no pool. No change.
              </p>
            </Box>
            <Box label="3. The draft you edit and sign">
              <p className={s.draft}>
                Considered. MLS records show this home was fully remodeled in 2025 and has an inground pool and a lake
                lot. The subject has none of these features and was rated C3. Using this sale would require significant
                adjustments for condition, pool and view. Comparables 1 and 2 are in the subject&apos;s subdivision, have
                similar condition ratings and no pools, and were considered more reliable indicators.{" "}
                <span className="flag">[APPRAISER: confirm your conclusion.]</span>
              </p>
            </Box>
            <p className={s.demoFoot}>
              Gaps are marked for you, never guessed. <a href="/samples">See five full sample replies</a>
            </p>
          </div>
        </div>
      </Section>

      <Section id="how" label="How it works" labelledBy="h-how">
        <h2 className="t-h2" id="h-how">
          Three steps. You sign the last one.
        </h2>
        <ol className={`${s.cells} ${s.c3}`}>
          <li>
            <span className="t-label">Step 1</span>
            <h3 className="t-h3">Send the request</h3>
            <p>
              Paste it into the {open ? <a href="#draft">form</a> : "form"} or forward the email, with a few lines of notes. Swap the
              borrower name, subject address and loan number for [borrower], [subject] and [loan].
            </p>
          </li>
          <li>
            <span className="t-label">Step 2</span>
            <h3 className="t-h3">Get a draft back</h3>
            <p>
              Sent by 2 pm US Central on a weekday, it comes back that day. Later, by noon the next business day. Every
              item is answered in the request&apos;s own order.
            </p>
          </li>
          <li>
            <span className="t-label">Step 3</span>
            <h3 className="t-h3">Edit, sign, send</h3>
            <p>
              Change anything that doesn&apos;t sound like you and paste it into your addendum. Stip never sends anything
              to your client.
            </p>
          </li>
        </ol>
        <p className={s.aiNote}>
          <strong>Who writes it:</strong> each draft is written with Claude, an AI model made by Anthropic, using only
          your request and your notes. Every draft is then checked line by line against your request and notes before it reaches you.
        </p>
      </Section>

      <Section id="price" label="Price" labelledBy="h-price">
        <h2 className="t-h2" id="h-price">
          Try one free. Then $29 a month.
        </h2>
        <div className={s.price}>
          <div>
            <span className="t-label">First draft</span>
            <div className={s.amt}>$0</div>
            <p className={s.note}>One revision request, drafted and checked line by line. No card, no account.</p>
            {open ? (
              <ButtonLink href="#draft" className={s.btn}>
                Get a free draft
              </ButtonLink>
            ) : (
              <p className={s.note}>
                <strong>Opens in early November.</strong>
              </p>
            )}
          </div>
          <div>
            <span className="t-label">Membership</span>
            <div className={s.amt}>
              $29<span>a month</span>
            </div>
            <Checks
              className={s.checks}
              items={[
                { text: "Every revision request on your own assignments, drafted the same business day" },
                { text: "Your own forwarding address, and a private library of past replies so drafts sound like you" },
                { text: "Cancel any time. Your $29 price holds as long as you stay." },
              ]}
            />
            {open ? (
              <p className={s.join}>
                Already tried a draft?{" "}
                {stripe ? (
                  <a href={stripe}>Join for $29 a month</a>
                ) : (
                  <ButtonLink href={stripe} variant="secondary" envName={ENV_NAMES.stripePaymentLink}>
                    Join for $29 a month
                  </ButtonLink>
                )}
              </p>
            ) : (
              <p className={s.join}>Membership opens in early November.</p>
            )}
          </div>
        </div>
      </Section>

      <Section id="faq" label="Questions" labelledBy="h-faq">
        <h2 className="t-h2" id="h-faq">
          Questions appraisers ask first.
        </h2>
        <dl className={s.faq}>
          <div>
            <dt>Will it ever suggest a different value, comp or adjustment?</dt>
            <dd>
              No. It writes up the decisions in your notes and nothing else. It only answers the kinds of requests
              lenders are allowed to make (consider more sales, explain or support, correct errors). Anything that reads
              like pressure on value is flagged &quot;Appraiser only&quot; and not drafted.
            </dd>
          </div>
          <div>
            <dt>Is this OK under USPAP? Who&apos;s responsible?</dt>
            <dd>
              You are, for every word you sign, as with any software you use. Treat the draft like a trainee&apos;s
              first pass and read every line. Sharing assignment details with an outside service is your call under
              USPAP&apos;s confidentiality rules, which is why we ask you to remove borrower details first.
            </dd>
          </div>
          <div id="privacy">
            <dt>What happens to what I send?</dt>
            <dd>
              Common identifiers are stripped out before drafting and put back in your copy. Your request is used only
              to write your draft, under terms that don&apos;t allow AI training on it. A separate review step reads it to check the draft, and a person sees it only if that check can't decide. We delete the request and draft from our own systems within 7 days. Our email providers keep copies for a limited time, then delete them: up to 30 days for emails we send you, and up to 45 days for emails you send us.{" "}
              <a href="/terms">Full privacy details</a>.
            </dd>
          </div>
          <div>
            <dt>Does it work with my form software?</dt>
            <dd>
              It doesn&apos;t plug in. You send text and copy the reply out, so it works alongside a la mode, ClickFORMS,
              ACI or anything else.
            </dd>
          </div>
          <div>
            <dt>How do I cancel?</dt>
            <dd>
              Reply &quot;cancel&quot; to any Stip email, or use the billing link in your welcome email. You won&apos;t be
              charged again.
            </dd>
          </div>
          <div>
            <dt>Who is behind Stip?</dt>
            <dd>
              Stip is independent software for appraisers. We&apos;re not appraisers, an AMC or a lender, which is
              exactly why Stip doesn&apos;t touch valuation.
              {config.personaName && config.contactEmail ? (
                <>
                  {" "}
                  Questions about Stip itself go to {config.personaName} at{" "}
                  <a href={`mailto:${config.contactEmail}`}>{config.contactEmail}</a>.
                </>
              ) : null}
            </dd>
          </div>
        </dl>
      </Section>

      {open ? (
        <Section id="draft" label="Free draft" labelledBy="h-draft">
          <h2 className="t-h2" id="h-draft">
            Send your worst revision request. The first draft is free.
          </h2>
          <p className="measure">
            No card, no account. Paste it below, or forward it to <MailLink email={config.replyEmail} />.
          </p>
          <div className={s.intake}>
            <IntakeForm replyEmail={config.replyEmail} endpoint={config.intakeEndpoint} />
            <aside className={s.side} aria-label="Before you send">
              <Box label="Remove before you send">
                <Checks
                  className={s.sideChecks}
                  items={[
                    { text: "Borrower name: write [borrower]" },
                    { text: "Subject address: write [subject]" },
                    { text: "Loan or order number: write [loan]" },
                  ]}
                />
                <p className={`t-small ${s.sideNote}`}>
                  Comparable addresses can stay. They&apos;re public sales.
                </p>
              </Box>
            </aside>
          </div>
        </Section>
      ) : (
        <Section id="draft" label="Opening soon" labelledBy="h-draft">
          <h2 className="t-h2" id="h-draft">
            Opening in early November.
          </h2>
          <p className="measure">
            Stip isn&apos;t taking requests yet. The free first draft and the $29 membership both open in early
            November.
          </p>
          <p className="measure">
            Until then, see what a reply looks like in the <Link href="/samples">five sample replies</Link> (all
            invented), or read the <Link href="/guides">guides</Link>.
          </p>
        </Section>
      )}
    </Sheet>
  );
}
