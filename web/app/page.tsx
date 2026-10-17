import { Box, Entry, SampleTag, ValueBox } from "@/components/Box";
import { ButtonLink } from "@/components/Button";
import { Checks } from "@/components/Checks";
import {
  GridClosing,
  GridHead,
  GridMeta,
  GridNote,
  GridRow,
  GridSummary,
  GridValue,
  Inset,
  SignatureStrip,
} from "@/components/ConditionGrid";
import { GroupTag } from "@/components/GroupTag";
import { IntakeForm } from "@/components/IntakeForm";
import { MailLink, Value } from "@/components/Missing";
import { Section } from "@/components/Section";
import { Sheet } from "@/components/Sheet";
import { config, ENV_NAMES } from "@/lib/config";
import s from "./page.module.css";

/* One text run when the name is set, so the line shapes exactly like the HTML. */
function withFounder(before: string, after: string) {
  const name = config.founderName;
  if (name) return <>{before + name + after}</>;
  return (
    <>
      {before}
      <Value value={null} env={ENV_NAMES.founderName} />
      {after}
    </>
  );
}
const stripe = config.stripePaymentLink;

export default function Home() {
  const useEndpoint = config.intakeEndpoint !== null;
  return (
    <Sheet
      homeHref="#top"
      formLine="Revision response desk · for US residential appraisers"
      fileNo="yours"
      navLabel="Sections"
      nav={[
        { href: "#how", label: "How it works" },
        { href: "#sample", label: "Sample" },
        { href: "#boundary", label: "Boundary" },
        { href: "#price", label: "Price" },
        { href: "#faq", label: "FAQ" },
        { href: "#privacy", label: "Privacy" },
      ]}
      draftHref="#draft"
      footerLeft="Stip Form ST-1 · October 2026"
      legalNote="Not affiliated with Fannie Mae, Freddie Mac, The Appraisal Foundation or any AMC. Quotes are from public posts and pages, linked to their sources."
    >
      <Section id="top" label="The desk" labelledBy="h-top" hero>
        <div className={s.heroGrid}>
          <div>
            <p className="t-label">For US residential appraisers · UAD 3.6 and 2.6</p>
            <h1 className="t-display" id="h-top">
              Revision requests, answered in your words the same business day.
            </h1>
            <p className="lede">
              Paste or forward the AMC or lender conditions with a few lines of notes. You get back a numbered reply
              that answers each item, points to the right page of your report, and flags anything that looks like
              pressure on value. You edit it, sign it and send it.
            </p>
            <div className="ctas">
              <ButtonLink href="#draft">Get a free draft</ButtonLink>
              <ButtonLink href="/samples" variant="secondary">
                See five sample replies
              </ButtonLink>
            </div>
            <p className={s.fine}>First draft free, no card. Then $29 a month as a founding member, cancel any time.</p>
          </div>
          <div>
            <Box
              label={
                <>
                  Filled by Stip, edited by you <SampleTag />
                </>
              }
            >
              <Entry k="Item 2">Levels in Unit corrected to 3, so it matches the three rows in Level and Room Detail.</Entry>
              <Entry k="Item 3">
                References to &quot;GLA&quot; replaced with &quot;finished area above grade,&quot; consistent with the
                Area Breakdown.
              </Entry>
              <Entry k="Item 1">
                <span className="flag">[APPRAISER: edit this sentence so it states your actual reasoning.]</span>
              </Entry>
            </Box>
            <ValueBox />
            <p className={s.bound}>
              Stip never forms, suggests, defends or changes an opinion of value. It doesn&apos;t pick comps or propose
              adjustments. A request that reads like value pressure is flagged for you and left undrafted.
            </p>
          </div>
        </div>
      </Section>

      <Section id="uad" label="Why now" labelledBy="h-uad">
        <h2 className="t-h2" id="h-uad">
          UAD 3.6 starts November 2. The stips will change with it.
        </h2>
        <dl className={s.dates}>
          <div>
            <dt>Nov 2, 2026</dt>
            <dd>
              The UAD 3.6 mandate begins. A single, dynamic Uniform Residential Appraisal Report replaces the 1004,
              1073, 2055 and the other GSE forms. In the GSEs&apos; words, &quot;The November 2, 2026 mandate is not
              changing.&quot;
            </dd>
          </div>
          <div>
            <dt>Until May 19, 2027</dt>
            <dd>
              Lenders that requested the GSEs&apos; one-time policy exception may keep sending new UAD 2.6 reports. For
              about six months, some of your clients will want 3.6 and others 2.6.
            </dd>
          </div>
          <div>
            <dt>May 20, 2027</dt>
            <dd>UAD 3.6 becomes mandatory for all new submissions. UAD 2.6 is retired on June 28, 2027.</dd>
          </div>
        </dl>
        <div className="measure">
          <p>
            The new form adds discrete fields where you used to write commentary. Examples include Comparable Weight,
            an area breakdown that replaces &quot;GLA&quot;, and level-by-level room detail. Appraisers widely quote a
            figure of about 1,600 required or conditionally required fields, against roughly 150 to 200 on the 1004.
            The GSEs have not published a field count; that figure comes from an AppraisersForum discussion.
          </p>
          <p>
            The GSEs have already published the mistakes their reviewers are seeing in early 3.6 reports: old
            &quot;canned&quot; commentary that contradicts the new Comparable Weight field, &quot;GLA&quot; wording,
            room tables that don&apos;t match the level count, and pools entered in the wrong row of the grid. Expect
            these to come back as revision requests. Stip knows the 3.6 terms, so answers to them are short and
            correct.
          </p>
        </div>
        <p className={s.src}>
          Sources: Freddie Mac and Fannie Mae,{" "}
          <a href="https://sf.freddiemac.com/docs/pdf/uad-temporary-policy-exception-sept-2026.pdf">
            Temporary Policy Exception (September 30, 2026)
          </a>
          , <a href="https://sf.freddiemac.com/docs/pdf/fact-sheet/uad-redesign-timeline.pdf">UAD redesign timeline</a>,{" "}
          <a href="https://sf.freddiemac.com/docs/pdf/uad-lessons-learned-job-aid.pdf">
            UAD 3.6 Job Aid: Lessons Learned (June 23, 2026)
          </a>
          , <a href="https://sf.freddiemac.com/tools-learning/uniform-mortgage-data-program/uad">Freddie Mac UAD page</a>.
          Field count: <a href="https://appraisersforum.com/forums/goto/post?id=3596926">AppraisersForum, February 2026</a>.
        </p>
      </Section>

      <Section id="problem" label="In their words" labelledBy="h-problem">
        <h2 className="t-h2" id="h-problem">
          Revision requests are unpaid time.
        </h2>
        <p className="measure">
          Many repeat what&apos;s already in the report, and some come from software or from another appraiser&apos;s
          comps.
        </p>
        <div className={s.quotes}>
          <blockquote className={s.q}>
            <p>
              &quot;I got a revision request from NAN asking me to comment why I didn&apos;t use certain comps. 3 comps
              and 3 rental comps. They said that they had ordered two reports and the other appraiser had used different
              comps.&quot;
            </p>
            <cite>
              {"AppraisingLA123, Certified Residential, California, March 2026, "}
              <a href="https://appraisersforum.com/forums/goto/post?id=3599779">AppraisersForum</a>
            </cite>
          </blockquote>
          <blockquote className={s.q}>
            <p>
              &quot;I just get the &apos;Our super top secret AVM selected these sales as the best comps. Why didn&apos;t
              you use them?&apos;&quot;
            </p>
            <cite>
              {"OSU Beavers, Licensed Appraiser, Oregon, March 2026, "}
              <a href="https://appraisersforum.com/forums/goto/post?id=3600168">AppraisersForum</a>
            </cite>
          </blockquote>
          <blockquote className={s.q}>
            <p>
              &quot;Here&apos;s what&apos;s funny.... after going from 200 entries to 1,600 entries.... you&apos;re still
              going to get stipped and ROV requests&quot;
            </p>
            <cite>
              {"Surf Cat, Certified Residential, California, February 2026, "}
              <a href="https://appraisersforum.com/forums/goto/post?id=3596969">AppraisersForum</a>
            </cite>
          </blockquote>
          <blockquote className={s.q}>
            <p>
              &quot;they would find some frivelous reason to request a revision such as blurr out the person&apos;s
              shoe in the corner of the photo&quot;
            </p>
            <cite>
              {"MMing5000, appraiser trainee, California, 2019, "}
              <a href="https://appraisersforum.com/forums/goto/post?id=2890097">AppraisersForum</a>
            </cite>
          </blockquote>
        </div>
        <blockquote className={`${s.q} ${s.qAfter}`}>
          <p>
            &quot;Lenders, AMCs, and especially appraisers all want the same thing – fewer revisions. So why are we
            seeing more than ever?&quot;
          </p>
          <cite>
              {"Course description, American Society of Appraisers, "}
            <a href="https://learn.appraisers.org/products/iac22-rp-reducing-revisions-requests">
              &quot;Reducing Revisions Requests&quot;
            </a>
          </cite>
        </blockquote>
      </Section>

      <Section id="how" label="How it works" labelledBy="h-how">
        <h2 className="t-h2" id="h-how">
          Three steps. You sign the last one.
        </h2>
        <div className={`${s.cells} ${s.c3}`}>
          <div>
            <span className="t-label">Step 1</span>
            <h3 className="t-h3">Send the request</h3>
            <p>
              Paste it into the <a href="#draft">form below</a> or forward the email to{" "}
              <MailLink email={config.replyEmail} />. Replace the borrower name, subject address and loan number with
              [borrower], [subject] and [loan]. Add a few lines of notes: what you&apos;d say if you had time to say it
              well.
            </p>
          </div>
          <div>
            <span className="t-label">Step 2</span>
            <h3 className="t-h3">Get a draft the same business day</h3>
            <p>
              Requests received by 2 pm US Central, Monday to Friday, come back the same day. Later ones come back by
              noon the next business day. Every item is answered in the request&apos;s own order and numbering.
            </p>
          </div>
          <div>
            <span className="t-label">Step 3</span>
            <h3 className="t-h3">Edit, sign, send</h3>
            <p>
              Gaps are marked <span className="flag">[APPRAISER: ...]</span> and never guessed. Change anything that
              doesn&apos;t sound like you, then paste it into your addendum. Stip never sends anything to your client.
            </p>
          </div>
        </div>

        <div className={s.aiNote}>
          <span className="t-label">Who writes the draft</span>
          <p>
            {withFounder(
              "Each draft is written with Claude, an AI model made by Anthropic, using only your request and your notes. Then ",
              " reads it line by line before it reaches you. We say so up front because you should know, and because you sign what you send.",
            )}
          </p>
        </div>

        <h3 className="t-h3 sub">Every item is sorted before it&apos;s drafted</h3>
        <div className={`${s.cells} ${s.c4}`}>
          <div>
            <GroupTag>Answered, p. 9</GroupTag>
            <p>Your report already covers it. The reply cites the page.</p>
          </div>
          <div>
            <GroupTag>Quick fix</GroupTag>
            <p>A typo, a field, a photo label. The reply is a short table of corrections.</p>
          </div>
          <div>
            <GroupTag>Needs your input</GroupTag>
            <p>Drafted from your notes. Anything missing is flagged for you, never invented.</p>
          </div>
          <div className={s.hv}>
            <div className={s.pad}>
              <GroupTag appraiserOnly>Appraiser only</GroupTag>
              <p>
                A possible independence concern, such as a target value. Not drafted. Flagged for you, with a pointer
                to the lender&apos;s reconsideration of value process.
              </p>
            </div>
          </div>
        </div>
      </Section>

      <Section id="sample" label="Sample" labelledBy="h-sample" flush>
        <Inset>
          <h2 className="t-h2" id="h-sample">
            A UAD 3.6 revision request, drafted.
          </h2>
          <p className="measure">
            The four conditions below are modeled on issues the GSEs list in their UAD 3.6 Lessons Learned job aid, so
            they are the kinds of stips to expect from November.
          </p>
        </Inset>
        <GridMeta
          meta={{
            request: "Revision #1",
            client: "Sample Valuation Services (AMC)",
            subject: "[subject], Sampleton, TX",
            loan: "SAMPLE-5005",
            form: "URAR (UAD 3.6)",
          }}
        />
        <GridNote>
          Sample. The request, property, AMC, people and figures are invented. They are not from a real assignment.
        </GridNote>
        <GridHead />
        <GridRow
          n="1"
          condition={
            'Sales Comparison Approach: Comparable Weight is reported as Comp 1 50%, Comp 2 30%, Comp 3 20%. The Reconciliation of Sales Comparison Approach commentary states "all comparables were given equal consideration." Please reconcile.'
          }
          group="Needs your input"
        >
          The reported weights (Comparable 1 at 50%, Comparable 2 at 30%, Comparable 3 at 20%) reflect the
          appraiser&apos;s analysis. The commentary sentence stating equal consideration was carried over in error and
          has been replaced with:{" "}
          <blockquote>
            &quot;Comparable 1 received the most weight (50%) as the closest, most recent and most similar sale.
            Comparable 2 received 30% and Comparable 3 received 20% because they required larger adjustments.&quot;
          </blockquote>{" "}
          <span className="flag">[APPRAISER: edit this sentence so it states your actual reasoning.]</span>
        </GridRow>
        <GridRow
          n="2"
          condition="Unit Interior: Levels in Unit is 2, but Level and Room Detail lists 3 levels (including Basement). Please correct."
          group="Quick fix"
        >
          Corrected to 3, so it matches the three rows in Level and Room Detail (Basement, Level 1, Level 2).
        </GridRow>
        <GridRow
          n="3"
          condition={'Commentary refers to "GLA." Please use UAD 3.6 area terminology consistent with the Area Breakdown.'}
          group="Quick fix"
        >
          References to &quot;GLA&quot; in the commentary have been replaced with &quot;finished area above grade,&quot;
          consistent with the Area Breakdown.
        </GridRow>
        <GridRow
          n="4"
          condition={
            'The inground pool was entered in an added "Other" row in the General Information section of the grid. Please report it in Property Amenities as a Water Feature.'
          }
          group="Quick fix"
        >
          Moved from the added row in General Information to the Property Amenities section as a Water Feature. The
          adjustment amount is unchanged.
        </GridRow>
        <GridClosing label="Closing line, from your notes">
          These were reporting corrections. The opinion of value did not change.
        </GridClosing>
        <GridValue />
        <GridSummary s={{ items: 4, answered: 0, quickFix: 3, input: 1, appraiserOnly: 0, flags: 1 }} />
        <SignatureStrip />
        <Inset>
          <div>
            <h3 className="t-h3">What the draft did not do</h3>
            <Checks
              className={s.sampleChecks}
              items={[
                {
                  never: true,
                  text: "It did not change the comparable weights. It rewrote the commentary to match the weights you had already reported, and asked you to edit the reasoning.",
                },
                { never: true, text: "It did not move the pool adjustment amount. It moved only the row." },
              ]}
            />
            <div className="ctas">
              <ButtonLink href="/samples" variant="secondary">
                See all five samples
              </ButtonLink>
            </div>
          </div>
        </Inset>
      </Section>

      <Section id="boundary" label="Boundary" labelledBy="h-boundary">
        <h2 className="t-h2" id="h-boundary">
          What Stip does, and what it never does.
        </h2>
        <div className={s.two}>
          <div>
            <span className="t-label">It does</span>
            <Checks
              items={[
                {
                  text: "Sort each condition into one of four groups: already answered in your report (with the page), quick fix, needs your input, or possible independence concern.",
                },
                {
                  text: "Draft a numbered reply, and any addendum text, using only facts you give it: your notes and text you paste from your own report.",
                },
                {
                  text: (
                    <>
                      Mark every gap as <span className="flag">[APPRAISER: ...]</span> and never guess.
                    </>
                  ),
                },
                {
                  text: "Keep a private library of your past replies, if you ask it to, so the next draft sounds like you.",
                },
              ]}
            />
          </div>
          <div>
            <span className="t-label">It never</span>
            <Checks
              items={[
                { never: true, text: "Forms, suggests, defends or changes an opinion of value." },
                {
                  never: true,
                  text: "Picks comparables, or proposes adjustments, weights, condition ratings or quality ratings.",
                },
                {
                  never: true,
                  text: "Answers a request that asks you to reach a number. It flags the item for you and points to the lender’s formal reconsideration of value process.".replace(
                    "’",
                    "'",
                  ),
                },
                { never: true, text: "Sends anything. You edit, sign and send. Under USPAP, every word is still yours." },
              ]}
            />
          </div>
        </div>

        <h3 className="t-h3 sub">Where the line comes from</h3>
        <p className="measure">
          Federal valuation independence rules (Regulation Z, 12 CFR 1026.42) bar lenders and AMCs from trying to make
          the value rest on anything other than your independent judgment. The same rule lists what they may ask for.
          Stip helps you answer those requests and nothing else:
        </p>
        <blockquote className={`${s.q} ${s.reg}`}>
          <p>
            &quot;(i) Asking a person that prepares a valuation to consider additional, appropriate property
            information, including information about comparable properties, to make or support a valuation; (ii)
            Requesting that a person that prepares a valuation provide further detail, substantiation, or explanation
            for the person&apos;s conclusion about the value of the consumer&apos;s principal dwelling; (iii) Asking a
            person that prepares a valuation to correct errors in the valuation&quot;
          </p>
          <cite>
            12 CFR 1026.42(c)(3), <a href="https://www.law.cornell.edu/cfr/text/12/1026.42">full text</a>
          </cite>
        </blockquote>

        <h3 className="t-h3 sub">About the AI</h3>
        <p className="measure">
          Many appraisers distrust AI, for good reasons. As one put it, &quot;if we give our agency over to AI, we are
          not appraising, and we are not following USPAP&quot; (
          <a href="https://appraisersforum.com/forums/goto/post?id=3596930">J Grant, Certified Residential, Florida</a>
          ). We agree. Stip doesn&apos;t appraise. It handles the paperwork of answering, with your conclusions, in your
          words, for you to sign.
        </p>
      </Section>

      <Section id="draft" label="Free draft" labelledBy="h-draft">
        <h2 className="t-h2" id="h-draft">
          Send your worst revision request. The first draft is free.
        </h2>
        <p className="measure">
          No signup, no card. One request, one draft, checked by a person and back the same business day if it arrives
          by 2 pm US Central.
        </p>
        <div className={s.intake}>
          <IntakeForm replyEmail={config.replyEmail} endpoint={config.intakeEndpoint} />
          <aside className={s.side} aria-label="What happens next">
            <Box label="What happens next">
              <ol>
                <li>We confirm we&apos;ve got it, usually within the hour during US business hours.</li>
                <li>
                  Your draft comes back by email the same business day (by 2 pm US Central cutoff), or by noon the next
                  business day.
                </li>
                <li>
                  You edit, sign and send it. If it wasn&apos;t useful, a line on why helps, and we&apos;ll stop there.
                </li>
              </ol>
            </Box>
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
                Comparable addresses can stay. They&apos;re public sales. Your request and the draft are deleted within
                7 days of sending the draft.
              </p>
            </Box>
          </aside>
        </div>
      </Section>

      <Section id="price" label="Price" labelledBy="h-price">
        <h2 className="t-h2" id="h-price">
          One price, written once.
        </h2>
        <div className={s.price}>
          <div>
            <span className="t-label">First draft</span>
            <div className={s.amt}>$0</div>
            <p className={s.note}>
              One revision request, drafted with your notes and checked by a person. No card, no signup.
            </p>
            <ButtonLink href="#draft" variant="secondary" className={s.btn}>
              Get a free draft
            </ButtonLink>
          </div>
          <div>
            <span className="t-label">Founding member</span>
            <div className={s.amt}>
              $29<span>a month</span>
            </div>
            <Checks
              className={s.checks}
              items={[
                { text: "Every revision request on your own assignments, drafted the same business day" },
                { text: "Each draft checked line by line by a person before it reaches you" },
                { text: "A private library of your past replies, so drafts sound like you" },
                { text: "The self-serve paste-and-draft tool when it ships (coming), at the same price" },
                { text: "Cancel any time. You won't be charged again." },
              ]}
            />
            <p className={s.note}>
              The founding price stays at $29 for as long as you stay a member. The price for new members may go up
              when the self-serve tool ships.
            </p>
            <ButtonLink href={stripe} className={s.btn} envName={ENV_NAMES.stripePaymentLink}>
              Become a founding member
            </ButtonLink>
          </div>
          <div>
            <span className="t-label">Stip will never</span>
            <Checks
              className={s.checks}
              items={[
                { never: true, text: "Read or suggest an opinion of value" },
                { never: true, text: "Pick, drop or adjust comparables" },
                { never: true, text: "Touch your reconciliation" },
                { never: true, text: "Send anything on your behalf" },
              ]}
            />
            <div className={s.hzbox} role="img" aria-label="Hatched box: appraiser only">
              <span aria-hidden="true">Appraiser only</span>
            </div>
          </div>
        </div>
        <p className={`t-small ${s.firm}`}>
          Several appraisers in one firm? A firm plan is coming. Mention it when you write and we&apos;ll include you.
        </p>
      </Section>

      <Section id="faq" label="FAQ" labelledBy="h-faq">
        <h2 className="t-h2" id="h-faq">
          Questions appraisers ask first.
        </h2>
        <dl className={s.faq}>
          <div>
            <dt>Does it ever suggest a different value, comp or adjustment?</dt>
            <dd>
              No. It reports the decisions in your notes. If your notes don&apos;t say whether anything changed, the
              draft asks you to confirm.
            </dd>
          </div>
          <div>
            <dt>What happens if a request is really value pressure?</dt>
            <dd>
              That item isn&apos;t drafted. It&apos;s marked as a possible independence concern for you to review, with
              a note that a formal reconsideration of value has its own process through the lender.
            </dd>
          </div>
          <div>
            <dt>Is this allowed under USPAP?</dt>
            <dd>
              You stay responsible for everything you sign, as with any software you use. Treat the draft as you would
              a trainee&apos;s first pass: read every line. Sharing assignment details with any outside service is your
              call under USPAP&apos;s confidentiality rules, which is why we ask for de-identified requests and keep
              data handling strict (see <a href="#privacy">Privacy</a>).
            </dd>
          </div>
          <div>
            <dt>How fast is &quot;the same business day&quot;?</dt>
            <dd>
              Requests that arrive by 2 pm US Central, Monday to Friday, come back that day. Anything later comes back
              by noon US Central the next business day. If your client&apos;s deadline is tighter, say so in the
              request.
            </dd>
          </div>
          <div>
            <dt>Is there an app or a login?</dt>
            <dd>
              Yes. Sign in at <a href="/login">stiphq.com/login</a> with your email: we send you a one-time link, so
              there&apos;s no password. Your desk gives you your own forwarding address, lets you paste a request, and
              shows each one with its due time and what was removed before drafting. Your library keeps the replies
              you choose to save. A person still reads every draft before it comes back to you by email. A self-serve
              tool that gets you a draft in a few minutes is coming, and founding members get it at the same $29.
            </dd>
          </div>
          <div>
            <dt>What does &quot;cancel any time&quot; mean?</dt>
            <dd>
              Reply &quot;cancel&quot; to any Stip email, or use the billing link in your welcome email. You won&apos;t
              be charged again, and you can keep sending requests until the end of the month you&apos;ve paid for.
            </dd>
          </div>
          <div>
            <dt>Does it work with my form software?</dt>
            <dd>
              It doesn&apos;t plug into your form software. You send text in and copy the reply out, so it works
              alongside a la mode, ClickFORMS, ACI or anything else.
            </dd>
          </div>
          <div>
            <dt>Does it know UAD 3.6?</dt>
            <dd>
              Yes. It uses the redesigned URAR&apos;s terms (Comparable Weight, finished area above grade, Level and
              Room Detail, and so on) and the GSEs&apos; published common errors, so 3.6 field conditions get short,
              correct answers. It handles 2.6 too, since some lenders may stay on 2.6 until May 2027.
            </dd>
          </div>
          <div>
            <dt>Will my replies or reports be used to train AI?</dt>
            <dd>
              No. See <a href="#privacy">Privacy</a>.
            </dd>
          </div>
          <div>
            <dt>Who is behind this?</dt>
            <dd>
              {withFounder(
                "Stip is built by ",
                ", an independent software developer. I'm not an appraiser, which is exactly why Stip doesn't touch valuation. There's no team page because there's no team yet.",
              )}
            </dd>
          </div>
        </dl>
      </Section>

      <Section id="privacy" label="Privacy" labelledBy="h-privacy">
        <h2 className="t-h2" id="h-privacy">
          Appraisal work is confidential. Here is what happens to what you send.
        </h2>
        <div className={s.cols}>
          <div>
            <h3 className="t-h3">Drafts today (email, this page&apos;s form and your desk)</h3>
            <ul className={s.plist}>
              <li>
                Every request is redacted for common identifiers before drafting: the subject address, loan, order and
                file numbers, and borrower names. You&apos;ll see what was removed on the request and in your emails,
                and they&apos;re put back in the draft you receive.
              </li>
              <li>
                Redaction can miss a name that isn&apos;t labelled, so please still remove borrower names, subject
                addresses and loan numbers before sending.
              </li>
              {useEndpoint ? (
                <li>
                  The form on this page sends your request to Stip over an encrypted connection. Nothing else on the
                  page uploads anything.
                </li>
              ) : (
                <li>
                  The form on this page doesn&apos;t upload anything. It opens an email in your own mail app, which you
                  send.
                </li>
              )}
              <li>
                What you send is used only to write your draft. It&apos;s processed by Claude through Anthropic&apos;s
                API, under commercial terms that don&apos;t allow it to be used to train models. One person reads it to
                check the draft.
              </li>
              <li>
                We delete your request and the draft within 7 days of sending the draft, unless you ask us to keep the
                reply in your library.
              </li>
              <li>We never share or sell what you send, and never contact your clients.</li>
            </ul>
          </div>
          <div>
            <h3 className="t-h3">The self-serve tool (coming)</h3>
            <ul className={s.plist}>
              <li>
                Uploaded report files will be redacted the same way before drafting, and deleted automatically after 7
                days. Your reply library keeps only the reply text you choose to save, and you can delete it at any
                time.
              </li>
              <li>Your data won&apos;t be used to train any AI model, ours or anyone else&apos;s.</li>
              <li>Data will be encrypted in transit and at rest.</li>
            </ul>
            <h3 className="t-h3">Email list</h3>
            <p>
              If we emailed you, it was because your business email is published on your own website. Reply
              &quot;remove&quot; and you&apos;ll never hear from us again.
            </p>
            <p>
              Questions: <MailLink email={config.replyEmail} />
            </p>
          </div>
        </div>
      </Section>

      <Section id="terms" label="Terms" labelledBy="h-terms">
        <h2 className="t-h2" id="h-terms">
          Terms, in plain words.
        </h2>
        <ul className={`${s.plist} measure`}>
          <li>
            Stip provides draft correspondence only. It does not provide appraisals, appraisal reviews, valuation
            opinions, or legal or compliance advice.
          </li>
          <li>
            You&apos;re responsible for reviewing, editing and approving every draft before you use it, and for your
            compliance with USPAP, state law and your clients&apos; requirements.
          </li>
          <li>Don&apos;t submit information you aren&apos;t permitted to share. Remove borrower identifiers before sending.</li>
          <li>The free draft is one per appraiser.</li>
          <li>
            Founding membership is $29 a month, billed monthly through Stripe until you cancel. Cancel any time;
            you won&apos;t be charged again and can keep sending requests until the end of the paid month. The $29
            price holds for as long as your membership continues.
          </li>
          <li>We may stop offering the service. If we do, we&apos;ll refund the unused part of your current month.</li>
        </ul>
        <div className={`ctas ${s.termsCtas}`}>
          <ButtonLink href="#draft">Get a free draft</ButtonLink>
          <ButtonLink href={stripe} variant="secondary" envName={ENV_NAMES.stripePaymentLink}>
            Become a founding member
          </ButtonLink>
        </div>
      </Section>
    </Sheet>
  );
}
