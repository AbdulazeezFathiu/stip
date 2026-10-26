# Outreach

Plain text only: no HTML, images or tracking. Send one to one from a real inbox at the sending domain, trystip.com (never Subomi's monitored work address). The HTML templates in `email/` are for people who asked for a draft or paid, never for cold email. Personalise the line in brackets from the `personalisation_note` column of `leads.csv`.

Name: Stip. Placeholders: `{{FIRST_NAME}}`, `{{PERSONAL_LINE}}`, `{{FOUNDER_NAME}}`, `{{REPLY_EMAIL}}`, `{{SITE_URL}}`, `{{STRIPE_PAYMENT_LINK}}`, `{{BUSINESS_ADDRESS}}`.

---

## Subject lines

Pick one per send and rotate them, so you can see which gets replies.

1. `your worst revision request this week`
2. `a free draft reply to your next AMC condition`
3. `UAD 3.6 stips, drafted for you`

All three describe what the email offers. CAN-SPAM requires that subject lines aren't misleading.

---

## Email 1 (day 0)

```
Subject: your worst revision request this week

Hi {{FIRST_NAME}},

{{PERSONAL_LINE}}

I run Stip, a small service for residential appraisers that drafts
replies to AMC and lender revision requests. You send the conditions
with a few lines of notes, and you get back a numbered reply in your
words that points to the right page of your report, the same business
day.

It never touches the value. It doesn't pick comps, suggest adjustments
or defend a number. If a request reads like value pressure, it flags it
instead of answering. You edit and sign everything.

With 3.6 starting Nov 2, I expect a wave of field-level stips (comp
weight vs commentary, "GLA" wording, room tables), so I'm testing it now.

The offer: send me your worst revision request from this week, with
the borrower, address and loan number removed, plus a few notes, and
I'll send back a drafted reply, free, the same business day if it
reaches me by 2 pm Central.

To be upfront: the drafts are written with an AI model (Claude) and
checked line by line against your request and notes before they reach you. I'm a software
developer and I'm not an appraiser.

{{FOUNDER_NAME}}
Stip, {{SITE_URL}}

--
This is a one-time business email about a product. Reply "remove" and
I won't contact you again.
{{BUSINESS_ADDRESS}}
```

**Personal line examples** (one sentence, true, taken from their own site):
- Bolton: "Saw the UAD 3.6 explainer on your site, so you're clearly already thinking about the new form."
- Elmerick: "Your site lists AMC and GSE work in San Luis Obispo County, which is exactly who this is for."
- Hollis: "Your site covers FHA and refinance work across Northeast Florida, so I'd guess AMC conditions land on your desk weekly."
- Browne: "Congratulations on the certification. Your first certified year being the 3.6 year is quite a start."

Don't flatter, and don't mention anything you couldn't see on their public site.

---

## Follow-up 1 (day 3 or 4, reply in the same thread)

```
Subject: re: your worst revision request this week

Hi {{FIRST_NAME}},

Quick follow-up. Here's a sample of what comes back, with invented
details:

Request: "The borrower's agent has provided the following sales...
please consider and comment."
Notes: "Cedar Glen remodeled 2025, pool, lake lot. Subject C3, no pool.
Comps 1-2 same subdivision. No change."
Draft: "Considered. MLS records show this home was fully remodeled in
2025 and has an inground pool and a lake lot. The subject has none of
these features and was rated C3... After considering these sales, the
comparables selected and the opinion of value were not changed.
[APPRAISER: confirm before sending.]"

If you have one sitting in your inbox, forward it (identifiers removed)
and I'll draft it.

{{FOUNDER_NAME}}

--
Reply "remove" and I won't contact you again.
{{BUSINESS_ADDRESS}}
```

---

## Follow-up 2 (day 8 to 10, last email)

```
Subject: re: your worst revision request this week

Hi {{FIRST_NAME}},

Last note from me. The free draft offer stands through November, as 3.6
reports start coming back with conditions.

If you'd rather just start: founding membership is $29 a month, cancel
any time, and it covers every revision request on your own assignments,
drafted the same business day and checked line by line. The $29 holds for as
long as you stay.
{{STRIPE_PAYMENT_LINK}}

Either way, thanks for reading. I won't email again unless you reply.

{{FOUNDER_NAME}}

--
Reply "remove" to be taken off the list.
{{BUSINESS_ADDRESS}}
```

---

## After a free draft is delivered (one time only)

Send the draft with `email/draft-ready.html`, keeping the `FREE DRAFT ONLY` block. If you'd rather reply in plain text in the same thread, use this:

```
Hi {{FIRST_NAME}},

Draft is below. Edit anything that doesn't sound like you. The
[APPRAISER] flags mark where I need your call.

[draft]

If it saved you time: founding membership is $29 a month, cancel any
time. Every request after this one gets the same treatment, back the
same business day. {{STRIPE_PAYMENT_LINK}}
If it missed, a line on what was wrong would help me a lot.

{{FOUNDER_NAME}}
```

---

## Reply-handling guide

Answer within 4 business hours (US Central). Keep replies short, never argue, and respect a no the first time.

### 1. "I hate AI" / "AI is going to kill this profession"

Agree with what's true, restate the boundary, offer the exit, and stop.

```
Fair enough, and I think you're right that AI shouldn't be appraising.
This doesn't: it never touches the value, comps or adjustments. It only
drafts the reply letter from your own notes, and you sign it. But if
it's not for you, no problem at all. I've taken you off my list.
```

Then remove them. Don't send any more follow-ups, even if the reply sounded like it left the door open.

### 2. "Is this USPAP compliant? Who's liable?"

```
You stay responsible for anything you send, same as with any software,
so treat the draft like a trainee's first pass and read every line. It
only answers the kinds of requests lenders are allowed to make under
Reg Z (consider more sales, explain or support, correct errors) and
flags anything else. On confidentiality: I ask for requests with the
borrower, address and loan number removed, and I delete the request
and the draft from my own systems within 7 days of sending it. My email providers keep copies for up to 30 days (emails I send) and 45 days (emails sent to me), then delete them. If you'd want anything else from a USPAP standpoint, I'd
like to hear it.
```

### 3. "What do you do with my report data?"

```
For the free drafts: I only need the request text with identifiers
removed, plus your notes. It's used to write your draft, it isn't used
to train any model, and I delete it from my own systems within 7 days
of sending the draft. My email providers keep copies for up to 30 days (emails I send) and 45 days (emails sent to me), then delete them. The full details are on the site under Privacy: {{SITE_URL}}#privacy
```

### 4. "How much?" / "Send me the link"

```
It's $29 a month as a founding member, cancel any time, and that price
holds for as long as you stay: {{STRIPE_PAYMENT_LINK}}
It covers every revision request on your own assignments, drafted the same business day and checked line by line. Happy to do a free draft first if
you'd rather see it work.
```

### 5. "Not interested" / "Remove me" / no reason given

```
Understood. You're off the list. Thanks for letting me know.
```

Log the opt-out the same day and never contact that address again.

### Also likely: "I just use ChatGPT for this"

```
That works, and plenty of appraisers do. The differences here: it
won't touch the value or volunteer analysis, it flags value-pressure
items instead of answering them, it knows the 3.6 field names, and it
keeps a library of your past replies so they sound like you. If you
want to compare, send me one you've already answered and I'll draft
it blind.
```

---

## CAN-SPAM checklist (US)

Based on the FTC's [CAN-SPAM Act compliance guide](https://www.ftc.gov/business-guidance/resources/can-spam-act-compliance-guide-business). CAN-SPAM covers business-to-business email too. Penalties are up to $53,088 per violating email.

- [ ] **Accurate header information.** "From", "To" and "Reply-To" identify the real sender. Send from `{{FOUNDER_NAME}}` at a real inbox on trystip.com.
- [ ] **Subject line not deceptive.** The three subject lines above describe the offer. Don't fake "re:" on a first email. Only use "re:" for real follow-ups in the same thread.
- [ ] **Identified as an ad.** Each email's footer says it's a business email about a product.
- [ ] **Valid physical postal address** in every email: `{{BUSINESS_ADDRESS}}`. This can be a street address, a USPS PO box, or a private mailbox registered under USPS rules.
- [ ] **Clear opt-out:** "Reply 'remove'" in every email, including follow-ups.
- [ ] **Honour opt-outs within 10 business days** (aim for 1). Don't charge a fee or ask for anything beyond the reply. Don't sell or transfer the address.
- [ ] **Responsible for anyone sending on your behalf.** If a VA or tool sends for you, you're still liable.

Additional house rules (stricter than the law):
- Only addresses published on the appraiser's own business website (see `email_found_on` in `leads.csv`). No guessed or pattern-built addresses, and no scraped personal addresses.
- One email per shared inbox.
- Three emails maximum per person, then stop.
- No sending to anyone outside the US.
