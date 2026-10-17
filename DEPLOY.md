# Deploying Stip

Nothing here has been deployed, bought, sent or signed up for. This file lists every step, every placeholder and what Subomi has to provide. Steps marked **Subomi** need an account, a purchase or a decision.

---

## 1. What gets deployed

The Next.js app in **`web/`** (React, TypeScript, plain CSS), statically rendered, no backend. How to run, build and check it is in `web/README.md`.

| Path | What it is |
|---|---|
| `web/app/page.tsx` | Landing page (`/`) with the free-draft intake form |
| `web/app/samples/` | The five samples (`/samples`), styled as filled-in forms |
| `web/next.config.ts` | Security headers (the same CSP as before, fonts now self-hosted) and redirects from the old `.html` URLs |
| `web/.env.example` | Every value the site needs, with comments (section 4) |

The fonts (Archivo and IBM Plex Mono) are self-hosted by `next/font`, so the site makes no third-party requests. If they fail to load, the pages fall back to Helvetica/Arial and Menlo/Consolas.

`site/` holds the old static HTML version. It is superseded by `web/` and kept only as the visual reference; don't deploy it.

The emails in `email/` (copied unchanged to `web/emails/`) are not deployed. They are templates you fill and send from the mailbox.

## 2. The intake form: mailto, and why

The "Send my request" form **uses mailto**. Pressing the button checks the fields, then opens a filled-in email to the reply address (`NEXT_PUBLIC_REPLY_EMAIL`) in the appraiser's own mail app. They see exactly what they're sending and press send themselves.

Why mailto and not a form endpoint:
- **It works on day one with no backend**, no form service and no account.
- **No third party ever sees the request.** Revision requests are assignment material under USPAP's confidentiality rules. With mailto the text goes from the appraiser's mailbox to ours and nowhere else. A form service would be one more processor to explain in the privacy section.
- **It matches the privacy copy**, which says "the form on this page doesn't upload anything".
- **The appraiser keeps a copy** in their sent folder, which suits people who keep a workfile.

Limits, and how the page handles them:
- Some mail clients cut long mailto bodies. If the request and notes run past 1,800 characters, the page copies the full text to the clipboard and opens the email with "(paste here)".
- If no mail app opens (no default client, or a locked-down work PC), the page shows the full text in a box with a "Copy the text" button and the address to send it to.
- Forwarding the original email to the reply address always works and is mentioned in step 1 on the page.

**Switching to an endpoint later.** Leave `NEXT_PUBLIC_INTAKE_ENDPOINT` empty and mailto is used. Set it to an `https://` URL and the page POSTs JSON instead (`form, due, email, request, notes, redacted`). The build then does the three follow-on steps itself:
1. adds the endpoint's origin to the CSP `connect-src`;
2. swaps the privacy line "The form on this page doesn't upload anything" and the hint under the button for wording that says the form sends the request;
3. makes the "Send the draft to" email field required (with mailto it is optional because the sender's address is known).

## 3. Deploy to Vercel

1. **Subomi:** buy **stiphq.com** and **trystip.com** (both looked unregistered on 17 Oct 2026, see `names.md`). Buy them together.
2. Collect the site values (section 4). They go in as Vercel environment variables, not into the code.
3. Push the kit to a private GitHub repo (it is already a local git repo, see section 7), or deploy straight from the folder.
4. In Vercel: **New Project**, import the repo, set **Root Directory** to `web`. Vercel detects Next.js; leave the build settings at their defaults. Add the environment variables from section 4 (Production, and Preview if you want previews to work fully). Or from the terminal, inside `web/`: `vercel` for a preview, then `vercel --prod`.
5. Add the domain **stiphq.com** in the project's Domains settings and follow Vercel's DNS instructions (an A record or Vercel nameservers). Add `www.stiphq.com` redirecting to the apex.
6. Open the preview URL on a phone and a desktop, in light and dark, and submit the form once to your own inbox.
7. Promote to production.

The samples page is at `/samples`. `/samples.html` and `/index.html` redirect there and to `/`, so links to the old URLs still work.

## 4. Every placeholder

### Site (`web/`, as Vercel environment variables)

Each one replaces a `{{PLACEHOLDER}}` from the old HTML site. `web/.env.example` lists them with comments; copy it to `web/.env.local` for local work. A missing or malformed value shows a "not configured" marker on the page and a warning in the build log, never a broken link.

| Variable | Was | Where | What to put |
|---|---|---|---|
| `NEXT_PUBLIC_REPLY_EMAIL` | `{{REPLY_EMAIL}}` | Steps, form, privacy, footer | The requests inbox on stiphq.com, e.g. `drafts@stiphq.com`. **Never** Subomi's monitored work address |
| `FOUNDER_NAME` | `{{FOUNDER_NAME}}` | "Who writes the draft", FAQ | The name of the person who checks every draft |
| `NEXT_PUBLIC_STRIPE_PAYMENT_LINK` | `{{STRIPE_PAYMENT_LINK}}` | Price, Terms buttons | Stripe Payment Link for the $29/month founding subscription (`https://...`) |
| `BUSINESS_ADDRESS` | `{{BUSINESS_ADDRESS}}` | Legal footer | A real postal address (street, USPS PO box, or registered private mailbox) |
| `SITE_URL` | `{{SITE_URL}}` | `og:url` | `https://stiphq.com` |
| `NEXT_PUBLIC_INTAKE_ENDPOINT` | `{{INTAKE_ENDPOINT}}` | Intake form | **Leave empty** to use mailto (section 2) |

### Emails (`email/draft-ready.html`, `email/welcome.html`)

Each file lists its placeholders in a comment at the top. In short:

| Placeholder | What to put |
|---|---|
| `{{FIRST_NAME}}` | The appraiser's first name |
| `{{REQUEST_REF}}` | Your short reference, e.g. ST-1042 |
| `{{RECEIVED_AT}}`, `{{RETURNED_AT}}` | Times in US Central, e.g. "Oct 21, 2026, 9:12 am CT" |
| `{{ITEM_COUNT}}`, `{{ITEM_NOUN}}` | Number of items, and "item" or "items" |
| `{{FLAG_COUNT}}`, `{{FLAG_NOUN}}` | Number of `[APPRAISER: ...]` flags, and "flag" or "flags" |
| `{{DELETE_ON}}` | Deletion date, at most 7 days after sending |
| `{{NEXT_BILLING_DATE}}` | From Stripe, for the welcome email |
| `{{BILLING_PORTAL_LINK}}` | Stripe customer portal login link, where members cancel |
| `{{STRIPE_PAYMENT_LINK}}`, `{{REPLY_EMAIL}}`, `{{FOUNDER_NAME}}`, `{{BUSINESS_ADDRESS}}`, `{{SITE_URL}}` | As for the site |

In `draft-ready.html`, repeat the `ITEM ROW` block once per item, keep the copy-ready plain-text block in step with the table, and delete the `FREE DRAFT ONLY` block for members.

### Cold outreach (`outreach.md`)

`{{FIRST_NAME}}`, `{{PERSONAL_LINE}}` (from `leads.csv`), `{{FOUNDER_NAME}}`, `{{SITE_URL}}`, `{{STRIPE_PAYMENT_LINK}}`, `{{BUSINESS_ADDRESS}}`. Plain text only.

## 5. What Subomi must provide

1. **Domains:** stiphq.com (site, requests inbox) and trystip.com (cold email). Buy both.
2. **Mailboxes:** a requests inbox on stiphq.com (e.g. drafts@stiphq.com) and a sending inbox on trystip.com under your own name. Set SPF, DKIM and DMARC on both domains (your mail host gives the records). Warm the trystip.com inbox for about a week (a few real emails a day) before the first cold send on 20 Oct, or start from a personal Gmail if the domain isn't ready.
3. **Stripe:**
   - a Product "Stip founding membership" with a **$29/month recurring** price;
   - a **Payment Link** for it (this is `{{STRIPE_PAYMENT_LINK}}`), with the confirmation page or redirect set to `https://stiphq.com/#draft`;
   - the **customer portal** turned on with cancellation allowed at period end (its login link is `{{BILLING_PORTAL_LINK}}`);
   - payment notification emails on, so you know to send `welcome.html` the same business day.
4. **Postal address** for `{{BUSINESS_ADDRESS}}` (CAN-SPAM requires one in every commercial email).
5. **Your name** for `{{FOUNDER_NAME}}`.
6. **Anthropic API access** for drafting, under the commercial terms (no training on API data). The site promises this; keep drafting off consumer chat apps.
7. **Hours and capacity:** confirm you can turn drafts around by end of day US Central for requests in by 2 pm Central, Monday to Friday. If not, change the cutoff in the site, both emails, `outreach.md` and `BRIEF.md` together.

## 6. Launch gates

Don't deploy to production or send the first cold email until each line is done.

- [ ] **USPAP confidentiality check (from `BRIEF.md` section 5).** Ask a USPAP instructor, or post the question on AppraisersForum: does sending a de-identified revision request (borrower name, subject address and loan number removed) to an outside drafting service raise any USPAP confidentiality issue? Not legal advice, but get one appraiser-educator opinion in writing. If the answer adds a condition (for example client consent), put it in the FAQ and above the intake form before launch.
- [ ] **No placeholders left on the live pages.** The production build log has no `[stip] Not configured:` line, and the preview shows no "not configured" marker.
- [ ] **Never the monitored address.** Search `web`, `email` and `outreach.md` for Subomi's monitored work address; it appears nowhere.
- [ ] **Form test.** Submit a test request from a phone and a desktop; it arrives in the requests inbox.
- [ ] **Stripe test.** Buy the membership once in test mode, then cancel through the portal.
- [ ] **Privacy promises are real.** You have a calendar reminder or script to delete requests and drafts within 7 days, and a note of who keeps a reply library.
- [ ] **stipdesk.com re-checked.** It was registered on 16 July 2026; see whether a competitor has launched and adjust the pitch if so.

## 7. Repository

The kit is a git repository of its own (`git init` on 17 Oct 2026), committed under Subomi's git identity, with a private GitHub remote (`origin`). `.gitignore` excludes `.vercel/`, `.env*` (except `web/.env.example`), `node_modules/`, OS files and editor folders. `leads.csv` is committed: it contains business emails published on the appraisers' own sites, so keep the repo private if you push it.

## 8. Verification done (17 Oct 2026)

### The React site (`web/`)

- `npm run build` (all pages static) and `npm run lint` are clean; Vitest passes 41 tests, including parity of the intake logic with the original inline script.
- Screenshots of `/` and `/samples` against `site/index.html` and `site/samples.html` (same test values filled in) at 390, 900 and 1440 px, light and dark: same page heights and zero differing pixels in all 12 pairs (`web/scripts/compare.mjs`).
- axe-core (WCAG 2 A/AA and best practice): no violations on any render, the 404 page or an unconfigured build; no horizontal overflow; no console errors under the CSP.
- The intake form, driven through the same steps on both versions (`web/scripts/intake-e2e.mjs`): identical errors, focus, identifier notice, composed text, clipboard copy and long-text handling; with an endpoint set, identical JSON body and success and failure messages, with the email field now required.

### The original HTML site (`site/`)

Checked with headless Chromium (Playwright) at 390 px and 1440 px, light and dark, for `site/index.html` and `site/samples.html`:
- no horizontal overflow and no element past the viewport edge at either width;
- axe-core (WCAG 2 A/AA and best practice): no violations in any of the 8 renders;
- both Google Fonts load; pages also work under the `vercel.json` Content Security Policy;
- the intake form blocks an empty request and an unticked redaction box, moves focus to the first problem, flags a likely subject address and loan number, and composes the email text.

The emails were rendered at 390 px and 680 px, light and dark, with no overflow and no text under 12 px.

## 9. The backend (added 17 Oct 2026)

The working product now exists: `api/` (Python, mounted into the shared backend host under `/stip`) and the signed-in app in `web/app/(app)/`. Full run, deploy and settings guide: `api/README.md`. In short, on top of section 5, Subomi provides:

- **Postmark:** an account, a server with an inbound stream and an outbound stream, MX for `in.stiphq.com` to Postmark, a forward from `drafts@stiphq.com` to `drafts@in.stiphq.com`, sender DNS (SPF, DKIM, Return-Path), and short message retention.
- **Anthropic API key** (`ANTHROPIC_API_KEY`, shared host).
- **Stripe:** a restricted secret key, the webhook endpoint `https://<host>/stip/stripe/webhook` and its signing secret, the customer portal. Price `price_1URLprItIqiu5PpOewXljkED` and the payment link already exist.
- **Hosting:** the shared Render service, database and cron job (separate step), and `STIP_API_ORIGIN` on Vercel.
- **Time:** the review queue is a person checking every draft. Same-day drafts for requests in by 2 pm US Central need someone at `/admin` each business afternoon.

With the backend live, the site's free-draft form can post into the pipeline: set `NEXT_PUBLIC_INTAKE_ENDPOINT=https://stiphq.com/api/intake/form` (section 2). Two lines of site copy are now behind the product (the FAQ "Is there an app or a login? Not yet." and redaction listed as "coming"); see `api/README.md`, "Gaps".
