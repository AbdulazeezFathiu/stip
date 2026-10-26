import type { Metadata } from "next";
import { MailLink } from "@/components/Missing";
import { Section } from "@/components/Section";
import { Sheet } from "@/components/Sheet";
import { config, open } from "@/lib/config";
import s from "./page.module.css";

export const metadata: Metadata = {
  title: "Stip: privacy and terms",
  description: "What happens to the revision requests you send Stip, and the terms of the service, in plain words.",
};

export default function Terms() {
  const useEndpoint = config.intakeEndpoint !== null;
  return (
    <Sheet
      homeHref="/"
      formLine="For US residential appraisers"
      navLabel="Site"
      nav={[
        { href: "/#how", label: "How it works" },
        { href: "/#price", label: "Price" },
        { href: "/#faq", label: "Questions" },
      ]}
      draftHref="/#draft"
      legalNote="Not affiliated with Fannie Mae, Freddie Mac, The Appraisal Foundation or any AMC."
    >
      <Section id="privacy" label="Privacy" labelledBy="h-privacy">
        <h1 className="t-h2" id="h-privacy">
          Appraisal work is confidential. Here is what happens to what you send.
        </h1>
        <ul className={`${s.plist} measure`}>
          <li>
            Every request is redacted for common identifiers before drafting: the subject address, loan, order and file
            numbers, and borrower names. You&apos;ll see what was removed, and it&apos;s put back in the draft you
            receive.
          </li>
          <li>
            Redaction can miss a name that isn&apos;t labelled, so please still remove borrower names, subject addresses
            and loan numbers before sending.
          </li>
          {!open ? (
            <li>
              Stip isn&apos;t taking requests yet; it opens in early November. Nothing on this site uploads anything.
            </li>
          ) : useEndpoint ? (
            <li>
              The form on the home page sends your request to Stip over an encrypted connection. Nothing else on the site
              uploads anything.
            </li>
          ) : (
            <li>
              The form on the home page doesn&apos;t upload anything. It opens an email in your own mail app, which you
              send.
            </li>
          )}
          <li>
            What you send is used only to write your draft. It&apos;s processed by Claude through Anthropic&apos;s API,
            under commercial terms that don&apos;t allow it to be used to train models. A separate review step reads it to check the draft, and a person sees it only if that check can&apos;t decide.
          </li>
          <li>
            We delete your request and the draft from our own systems within 7 days of sending the draft, unless you ask
            us to keep the reply in your library. Our email providers keep copies of emails for a limited time, then delete them: Resend, which delivers the emails we send you, for up to 30 days, and Postmark, which receives the requests you email to us, for up to 45 days.
          </li>
          <li>We never share or sell what you send, and never contact your clients.</li>
          <li>
            If we emailed you, it was because your business email is published on your own website. Reply
            &quot;remove&quot; and you&apos;ll never hear from us again.
          </li>
        </ul>
        {open || config.replyEmail ? (
          <p className="measure">
            Questions: <MailLink email={config.replyEmail} />
          </p>
        ) : null}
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
            Membership is $29 a month, billed monthly through Stripe until you cancel. Cancel any time; you won&apos;t be
            charged again and can keep sending requests until the end of the paid month. The $29 price holds for as long
            as your membership continues.
          </li>
          <li>We may stop offering the service. If we do, we&apos;ll refund the unused part of your current month.</li>
        </ul>
      </Section>
    </Sheet>
  );
}
