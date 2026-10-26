# Stip: launch brief

Name: **Stip** (decided 17 October 2026, see `names.md`). Site stiphq.com, sending domain trystip.com, neither bought yet. First prepared 17 October 2026 as a pre-sell under the working name Condition Desk; reworked the same day into a working service with no pre-order. Nothing in this kit has been sent, posted, deployed, bought or registered.

---

## Read first: facts that differ from the research

Each fact was checked against Fannie Mae and Freddie Mac documents. Fannie Mae's site returned 403 to automated reads, so the joint GSE documents were read from Freddie Mac's UAD page. These are joint documents, issued by both GSEs.

1. **2 November 2026 is still the mandate, but some lenders can keep using UAD 2.6 until 19 May 2027.** On 30 September 2026 the GSEs announced a one-time "temporary policy exception". A seller that requests it may keep submitting new UAD 2.6 reports to UCDP from 2 November 2026 to 19 May 2027, and resubmissions until 27 June 2027. From 1 March 2027 those 2.6 reports get reduced functionality (risk score 99/999, no rep and warrant relief). UAD 3.6 becomes mandatory for everyone on 20 May 2027, and 2.6 is retired on 28 June 2027. The GSEs also wrote: "The November 2, 2026 mandate is not changing."
   *Effect on the pitch:* don't say "every report must be 3.6 on 2 Nov". Say "the 3.6 mandate starts 2 Nov. Some lenders have an extension to May 2027, so for six months you may be filing both formats for different clients." That makes the pain worse.
   Sources: [Temporary Policy Exception announcement, 30 Sep 2026](https://sf.freddiemac.com/docs/pdf/uad-temporary-policy-exception-sept-2026.pdf), [UAD redesign timeline](https://sf.freddiemac.com/docs/pdf/fact-sheet/uad-redesign-timeline.pdf), [Freddie Mac UAD page](https://sf.freddiemac.com/tools-learning/uniform-mortgage-data-program/uad).
2. **"From about 200 fields to over 1,600" is not a GSE figure.** No GSE document I found gives a field count. The figure comes from one AppraisersForum post (Feb 2026) by user "jpowers", whose profile says "IT Professional-Appraisal Related", not an appraiser: "A 1004 had roughly 150-200 fields. The 3.6 dynamic form has over 1,600 required or conditionally required fields." ([post](https://appraisersforum.com/forums/goto/post?id=3596926)). Appraisers in the thread repeated it. The site says the GSEs have published no count and that the figure comes from forum discussion.
3. **Small attribution fixes to the research quotes.** The quotes exist, but:
   - "after going from 200 entries to 1,600 entries.... you're still going to get stipped and ROV requests" is by *Surf Cat* (Certified Residential, CA), post 3596969. The research linked post 3596963, which is djd09's "1,600 entries...there goes cheap and fast". The research also had "stripped" where the original says "stipped".
   - "if we give our agency over to AI, we are not appraising, and we are not following USPAP" is by *J Grant* (Certified Residential, FL), post 3596930.
   - "There is a design department in Hell" and "At some point it is just not worth it anymore" are both by *Doug Wegener* (Certified Residential, OR), posts 3511954 and 3511975. The research linked 3511959, which is another member's post.
4. **What UAD 3.6 actually changes** (GSE wording): a single "flexible and dynamic report" replaces all GSE appraisal forms (1004, 1073, 1075, 2055, 1004C, 2090, 2095, 1025, 1004D and others), on the MISMO 3.6 data model. The GSEs say it "covers all property types, improves the review process and reduces revisions". Discrete data is placed in sections "designed to reduce reliance on addenda". There are new fields, such as Comparable Weight, area terms that replace "GLA" (finished area above grade, nonstandard area and others, measured to ANSI), and a defects table with recommended action and estimated cost. Sources: [Freddie Mac UAD page](https://sf.freddiemac.com/tools-learning/uniform-mortgage-data-program/uad), [UAD redesign snapshot](https://sf.freddiemac.com/docs/pdf/other/uad-redesign-snapshot.pdf), [Mapping legacy forms to URAR](https://sf.freddiemac.com/docs/pdf/functioning-without-form-numbers-mapping-legacy-forms-to-URAR.pdf), [ANSI job aid](https://sf.freddiemac.com/docs/pdf/uad-ansi-reporting-requirements-job-aid.pdf).
5. **The GSEs have already published a list of common 3.6 mistakes.** Their *Lessons Learned* job aid (23 June 2026) lists the errors reviewers are catching. Examples: canned 2.6 commentary that contradicts the new Comparable Weight field, "GLA" wording, Levels in Unit not matching the room table, and pools entered in the wrong grid row. These are the revision requests appraisers will get in November. Demo 5 is built on them. [Job aid](https://sf.freddiemac.com/docs/pdf/uad-lessons-learned-job-aid.pdf)
6. **New since the research:** the Appraisal Standards Board adopted **Advisory Opinion 41** (use of technology, including AI) on 23 April 2026. Secondary sources say it holds that technology doesn't replace the appraiser's judgment or responsibility. I could not read the AO text itself (the publisher's page blocked automated reads), so the site says only that the appraiser stays responsible for every word. Secondary source: [Valligent, June 2026](https://www.valligent.com/2026/06/01/why-advisory-opinion-41-matters-to-real-estate-appraisers/).
7. **Watch item:** a search snippet says McKissock is running an AI clinic called "Managing Revisions & AMC Communication" on 5 January 2027 (the page returned 403, so I couldn't verify it). It shows the use case is recognised, and the main alternative is a course plus ChatGPT.

---

## 1. The offer

**Sell now, with no pre-order.** Subomi rejected pre-orders on another product: people should get value the day they pay. So Stip is sold as a working service from day one. The self-serve tool comes later and is described as "coming" only where that is honest.

**One line:** paste or forward a revision request with a few notes, and get a drafted reply the same business day, in your own words. It never touches your value.

**What the appraiser gets today**
- They paste a request into the form on the site, or forward the AMC or lender email to `{{REPLY_EMAIL}}`, with the borrower name, subject address and loan number replaced by [borrower], [subject] and [loan], plus a few lines of notes.
- A drafted reply comes back by email **the same business day** if the request arrives by **2 pm US Central, Monday to Friday**; later requests come back by noon US Central the next business day.
- Each draft is written with Claude using the drafting prompt (`demo/README.md`) and only the request and notes, then **checked line by line against the request and notes** by a separate review step (never claimed as a person) before it is sent. Say this plainly: "drafted with Claude, checked by me".
- Each item is sorted first: already answered (with page), quick fix, needs your input, or independence concern (flagged "Appraiser only", not drafted).
- A private library of past replies, kept on request, so later drafts sound like them.
- Knows the UAD 3.6 terms and the GSEs' published common errors, and handles 2.6 too.

**What it never does**
- Form, suggest, defend or change an opinion of value, comparable selection, adjustment, weight or rating.
- Answer a request that looks like value pressure. It flags it instead, with a pointer to the formal reconsideration of value process.
- Send anything. The appraiser edits, signs and sends.

**Price**
- **First draft free.** One revision request per appraiser. No card, no signup.
- **Founding member: $29 a month, cancel any time.** Billed monthly through `{{STRIPE_PAYMENT_LINK}}` (a Stripe subscription payment link). The $29 is kept for as long as the membership continues. Includes every revision request on their own assignments, drafted the same business day and checked by a person, the reply library, and the self-serve tool when it ships, at the same price.
- **Cancel:** reply "cancel" or use the Stripe customer portal (`{{BILLING_PORTAL_LINK}}`). No further charge; they keep sending requests until the end of the month already paid.
- **Later (coming, don't sell yet):** the self-serve paste-and-draft tool, and a firm plan. The price for new members may go up when the self-serve tool ships; the site says so.

The earlier founding pre-order (a prepaid year with refunds tied to a launch date) is withdrawn. Don't use it anywhere.

*Decide (Subomi):* the 2 pm US Central cutoff (change it in the site, the emails and `outreach.md` together if it doesn't fit your hours), and your weekly capacity. A human-checked draft takes roughly 10 to 20 minutes; decide how many members you can serve before the self-serve tool exists.

---

## 2. The sales mechanic

**Hook (free):** "Send me your worst revision request from this week, and I'll send back a drafted reply, free, the same business day."
- The appraiser pastes it into the site's form (which opens a filled-in email in their own mail app) or emails it to `{{REPLY_EMAIL}}`, identifiers removed, plus notes.
- Confirm receipt within the hour during US business hours.
- Draft with the prompt in `demo/README.md`, read every line, then send it with `email/draft-ready.html`.

**Conversion (paid):** the free draft email carries one short block: "If this saved you time, founding membership is $29 a month, cancel any time: [link]." Don't send it twice, and don't send it if they said the draft wasn't useful. The template marks this block `FREE DRAFT ONLY`.

**On payment:** send `email/welcome.html` the same business day, with their next billing date and the Stripe customer portal link. From then on, every request they send gets the same treatment with the conversion block removed.

**What a "yes" looks like:** an active $29 subscription. Replies like "cool, keep me posted" are tracked but don't count.

**Before you can run it, set up** (full list in `DEPLOY.md`):
- `{{STRIPE_PAYMENT_LINK}}`: a Stripe payment link for a $29/month recurring price. Stripe works for Subomi already (memory note).
- `{{BILLING_PORTAL_LINK}}`: the Stripe customer portal link, so members can cancel themselves.
- `{{REPLY_EMAIL}}`: a business inbox on stiphq.com for requests and drafts. **Not** Subomi's monitored work address.
- `{{BUSINESS_ADDRESS}}`: a real postal address, required by CAN-SPAM in every email.
- `{{FOUNDER_NAME}}`: the name shown on the site and in emails.
- `{{SITE_URL}}`: https://stiphq.com once bought and deployed.

---

## 3. Kill or keep (14 days)

**Window:** start emails Tuesday 20 October 2026 and close the test on Tuesday 3 November 2026, the day after the mandate. 14 days, with the mandate in the middle.

**Measured:** emails delivered, replies, free-draft requests, drafts delivered, drafts the appraiser said were useful, paid members, cancellations in the window, turnaround met (yes/no per draft), and hostile replies.

| Outcome after 14 days | Decision |
|---|---|
| **3 or more paying members** still active, and same-day turnaround met on at least 90% of drafts | **Keep.** Start the self-serve tool (2 to 3 weeks). Widen to the next 300 leads. |
| 1 to 2 paying, **or** 8 or more free-draft requests with 0 paying | **Extend 14 days** with 150 more leads and one AppraisersForum post (if the forum rules allow it). Re-decide on 17 November. |
| 0 paying **and** fewer than 4 draft requests | **Kill.** Cancel any subscriptions and refund the current month, send a short thank-you, park the idea. |
| Hostile replies outnumber neutral or positive ones 2 to 1 | **Kill the AI positioning.** The anti-AI sentiment is stronger than the pain. |
| More than half of free drafts called "not useful" | **Fix the drafting before selling more.** Pause outreach, rework the prompt on the failures, resume. |

Benchmarks for context (assumptions, not data): plain-text cold email to a verified, named list usually gets a 2 to 8% reply rate. On 63 sends, that's about 1 to 5 replies. The test is small, so treat the result as a direction to follow.

**Capacity check:** if paying members reach the number you said you can serve by hand, stop outreach until the self-serve tool ships. Missing the same-day promise breaks the offer.

---

## 4. Sending plan

**List:** `leads.csv` has 75 Certified Residential appraisers, each checked against the ASC National Registry (active credential), across TX (22), FL (23) and CA (30).
- 68 have a business email published on their own website.
- 7 have no email, only a contact form or phone. Skip them in this round, or use the site's contact form by hand, which is still a one-to-one business enquiry.
- Four firms share one inbox between two or three listed people: Aegis, Appraisal Brothers, Appraisal Associates of Central Texas and Finley. Send **one email per inbox**, to the first-listed person. That leaves **63 unique inboxes**. Richards Appraisal has a separate inbox for each person, so Sarah Richards and Isabel Browne can each get an email, with different first lines.

**From:** a real person's name at **trystip.com** (the sending domain; warm it up for a week before the first send, see `DEPLOY.md`). Replies come back to that inbox and are answered from it. If no domain is bought yet, a personal Gmail works for this volume. Never Subomi's monitored work address. Plain text, no images, no tracking pixels, one link at most.

**Cadence**
- Day 0 (Tue 20 Oct to Thu 22 Oct): about 20 a day, sent 8 to 10 am in the recipient's time zone (Texas and Florida first, California last). Personalise the first line from the `personalisation_note` column.
- Day 3 or 4: follow-up 1 (thread reply).
- Day 8 to 10: follow-up 2, then stop.
- Answer every reply within 4 business hours (US Central).

**Order:** send first to people whose notes point to lender or AMC work (for example Bolton, Elmerick, Marlow, Nolting, Hollis, Frankeny). Send last to estate- and attorney-focused practices, which get fewer AMC revisions.

**Compliance:** every email follows CAN-SPAM (see `outreach.md`). Log every opt-out within 1 business day and never email that address again. The law allows 10 business days.

**Tracking:** add columns to a copy of `leads.csv`: `sent_at, fu1_at, fu2_at, replied, draft_requested, draft_sent, draft_useful, turnaround_met, paid, cancelled, opted_out, tone (pos/neutral/hostile)`.

---

## 5. Handling the anti-AI sentiment honestly

Appraisers are right to be wary. They sign under USPAP, AMCs already use automated reviews against them ("Our super top secret AVM selected these sales as the best comps. Why didn't you use them?", [OSU Beavers, Licensed Appraiser, OR](https://appraisersforum.com/forums/goto/post?id=3600168)), and the profession has been told for years that software will replace it. J Grant's post is the line to respect: "if we give our agency over to AI, we are not appraising, and we are not following USPAP."

What we do:
1. **Say it plainly, once and early.** The site and the first email both say the drafts are written with a language model. Don't hide it, and don't use AI as the selling point.
2. **Draw the boundary in their terms.** It writes correspondence only. The draft says nothing about value except what the appraiser decided, and it flags anything that looks like pressure on value. The page quotes the actual Reg Z text on what lenders may ask (12 CFR 1026.42(c)(3)).
3. **Make the appraiser's control visible.** Every draft carries `[APPRAISER: confirm]` flags. Nothing is sent from the tool.
4. **Data respect.** Pasted text isn't used for model training. The free drafts ask for borrower details to be removed, Stip deletes requests and drafts from its own systems within 7 days of sending the draft (the email providers keep copies for up to 30 days for emails Stip sends, via Resend, and up to 45 days for emails sent to Stip, via Postmark inbound, and the copy says so), and the self-serve tool (when it ships) will auto-delete uploads after 7 days. USPAP has confidentiality rules, and sharing assignment details with any third party is a judgment the appraiser makes. Say so, and make redaction the default.
5. **Don't argue.** If someone says "I hate AI," agree that it shouldn't appraise, offer the one-line opt-out, and stop (see `outreach.md`).
6. **No fake proof.** No testimonials, user counts or team. The page names one person and says they're not an appraiser.

**Pre-launch check, required (not legal advice):** whether sending a de-identified revision request to a drafting service raises any USPAP confidentiality issue. Ask a USPAP instructor, or post the question on AppraisersForum. Asking in public also works as marketing. Do this before the first cold email goes out; `DEPLOY.md` lists it as a launch gate. If the answer is "only with client consent" or similar, add that to the FAQ and the intake form before launch.

---

## 6. Sources

**GSE and regulation**
- [Freddie Mac UAD page](https://sf.freddiemac.com/tools-learning/uniform-mortgage-data-program/uad): "The UAD 3.6 mandate is November 2, 2026", plus the "What is UAD 3.6?" text.
- [Temporary Policy Exception, 30 Sep 2026](https://sf.freddiemac.com/docs/pdf/uad-temporary-policy-exception-sept-2026.pdf) and [timeline](https://sf.freddiemac.com/docs/pdf/fact-sheet/uad-redesign-timeline.pdf).
- [UAD 3.6 Lessons Learned job aid, 23 Jun 2026](https://sf.freddiemac.com/docs/pdf/uad-lessons-learned-job-aid.pdf)
- [12 CFR 1026.42 (valuation independence), Cornell LII](https://www.law.cornell.edu/cfr/text/12/1026.42): (c)(1) on coercion, (c)(3) on permitted actions.
- Borrower-initiated ROV policies: GSE and HUD announcements of 1 May 2024 and Fannie Mae Selling Guide B4-1.3-12 (via [Consumer Finance Monitor](https://www.consumerfinancemonitor.com/2024/05/09/hud-fannie-mae-and-freddie-mac-issue-reconsideration-of-value-guidance-to-combat-appraisal-bias/); the Fannie Mae pages blocked automated reads).
- [FTC CAN-SPAM compliance guide](https://www.ftc.gov/business-guidance/resources/can-spam-act-compliance-guide-business)

**Appraisers in their own words (all fetched and checked on 16 to 17 Oct 2026)**
- Surf Cat, CR, CA, 22 Feb 2026: "after going from 200 entries to 1,600 entries.... you're still going to get stipped and ROV requests" ([post 3596969](https://appraisersforum.com/forums/goto/post?id=3596969))
- J Grant, CR, FL, 22 Feb 2026: "if we give our agency over to AI, we are not appraising, and we are not following USPAP" ([post 3596930](https://appraisersforum.com/forums/goto/post?id=3596930))
- AppraisingLA123, CR, CA, 5 Mar 2026: "I got a revision request from NAN asking me to comment why I didn't use certain comps... They said that they had ordered two reports and the other appraiser had used different comps." ([post 3599779](https://appraisersforum.com/forums/goto/post?id=3599779)) and "They hire the cheapest apprasiers, then ask me to comment why i didn't use that appraisers comps." ([post 3599856](https://appraisersforum.com/forums/goto/post?id=3599856))
- OSU Beavers, Licensed, OR, 6 Mar 2026: "Our super top secret AVM selected these sales as the best comps. Why didn't you use them?" ([post 3600168](https://appraisersforum.com/forums/goto/post?id=3600168))
- MMing5000, trainee, CA, 2019: "they would find some frivelous reason to request a revision such as blurr out the person's shoe in the corner of the photo" ([post 2890097](https://appraisersforum.com/forums/goto/post?id=2890097))
- Doug Wegener, CR, OR, May 2025: "At some point it is just not worth it anymore. It is getting close to that now." ([post 3511975](https://appraisersforum.com/forums/goto/post?id=3511975))
- Reader comment on Working RE: "AMCs virtually never take the appraiser's side in revision requests." ([workingre.com](https://www.workingre.com/appraisers-amcs-bridges/))
- American Society of Appraisers course ($69 non-member): "Lenders, AMCs, and especially appraisers all want the same thing – fewer revisions. So why are we seeing more than ever?" ([ASA](https://learn.appraisers.org/products/iac22-rp-reducing-revisions-requests))

## Files in this kit

| File | What it is |
|---|---|
| `BRIEF.md` | This document |
| `DEPLOY.md` | Deploy to Vercel, every setting, what Subomi must provide, launch gates |
| `names.md` | The name decision (Stip) and the earlier options |
| `design/DESIGN.md` | Binding design spec for direction A, "The Form" |
| `design/directions.html`, `design/RESEARCH.md` | The design pass the direction was chosen from (kept as history, uses the old working name) |
| `web/` | The site in Next.js: the landing page with the free-draft intake form (`/`) and the five samples styled as filled-in forms (`/samples`). See `web/README.md` |
| `site/` | The earlier static HTML version, superseded by `web/` and kept as the visual reference |
| `email/draft-ready.html` | Delivers a drafted reply (free draft and members) |
| `email/welcome.html` | Welcome for new founding members |
| `demo/` | The five samples as Markdown, plus `README.md` on the drafting prompt |
| `leads.csv` | 75 registry-verified leads |
| `outreach.md` | Plain-text cold emails, reply guide, CAN-SPAM checklist |

## Decisions for Subomi before anything goes live

1. **Buy the domains** stiphq.com and trystip.com (both looked unregistered on 17 Oct 2026). Watch stipdesk.com (registered July 2026, possible competitor).
2. **Cutoff and capacity.** The kit promises same business day for requests in by 2 pm US Central. Change it everywhere at once if it doesn't fit your hours, and decide how many members you can serve by hand.
3. **Fill the settings** listed in `DEPLOY.md` section 4. The reply inbox must not be Subomi's monitored work address.
4. **Privacy promises are commitments.** The site promises no training on data, deletion from Stip's own systems within 7 days (and says the email providers keep copies for up to 30 days for emails Stip sends and 45 days for emails sent to Stip), and a person checking each draft. Only publish them if you'll keep them. The Anthropic API's commercial terms exclude training on API data; keep it that way.
5. **USPAP confidentiality check** (section 5). Get one appraiser-educator opinion before the first send.
6. **Send or not.** Nothing has been sent. The list, copy and schedule are ready for 20 October if you approve.
