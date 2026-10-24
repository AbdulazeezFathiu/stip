# Stip web

The Stip marketing site in Next.js (App Router, TypeScript, plain CSS). It replaces the static
HTML in `../site/`, which stays in the repo as the visual reference. `../design/DESIGN.md` is
still the binding spec.

## Run it

```bash
cd web
npm install
cp .env.example .env.local   # then fill in the values
npm run dev                  # http://localhost:3000
```

Other scripts:

| Command | What it does |
|---|---|
| `npm run build` | Production build. Every page is static (`ensureStatic = "navigation"` in the root layout fails the build if one stops being static). |
| `npm start` | Serves the build. |
| `npm run lint` | ESLint (Next's core-web-vitals and TypeScript rules). |
| `npm test` | Vitest: the intake logic in `lib/intake.ts` checked against the original inline script from `site/index.html` (`tests/reference.ts`), plus config parsing. |

## Layout

| Path | What it is |
|---|---|
| `app/page.tsx` | Landing page (`/`), sections in the order DESIGN.md section 4 gives. Privacy and Terms are sections on it (`/#privacy`, `/#terms`), as in the HTML. |
| `app/samples/` | The five samples (`/samples`). The sample content is data in `samples.tsx`. |
| `app/not-found.tsx` | 404 page, in the form style. |
| `app/(app)/` | The product app: `/login` (magic link), `/dashboard` (desk, paste form, requests), `/dashboard/request?ref=`, `/library`, `/settings`, and the admin review queue `/admin` and `/admin/request?ref=`. Static shells; data loads in the browser from `/api`. DESIGN.md section 11. |
| `components/app/` | AppSheet and nav, the draft grid, app styles. |
| `lib/app-api.ts` | Browser client for the backend (`/api/*`, rewritten to the host's `/stip/*`). |
| `scripts/app-e2e.mjs` | Drives the app in a browser against a running API: sign-in, paste, redaction shown, review, the value check blocking an edit, approval, library; axe, overflow and console checks, light and dark, 390 and 1440 px. |
| `app/globals.css` | Design tokens (light, dark via `prefers-color-scheme`, and `data-theme` overrides), base styles and the shared type roles. |
| `components/` | Sheet (header, nav, footers), Section with margin label, Button, Box and the hatched ValueBox, ConditionGrid, GroupTag, Checks, IntakeForm. Each has a CSS Module. |
| `components/IntakeForm.tsx` | The free-draft form, the only client component. |
| `lib/intake.ts` | Intake logic: identifier check, validation, composing the email, mailto, endpoint payload. Browser only. |
| `lib/config.ts` | Reads every former `{{PLACEHOLDER}}` from the environment. |
| `emails/` | The two HTML email templates, unchanged copies of `../email/`. They are not part of the site. |
| `scripts/compare.mjs` | Screenshot parity check against the HTML site, plus axe, overflow and console checks. |
| `scripts/intake-e2e.mjs` | Drives the form on both versions through the same steps and diffs what a visitor sees. |

## Environment variables

All are read at build time. A missing or malformed value shows a visible
"not configured: NAME" marker on the page (and a warning in the build log), never a broken link.

| Variable | Was | Needed in browser | Notes |
|---|---|---|---|
| `NEXT_PUBLIC_REPLY_EMAIL` | `{{REPLY_EMAIL}}` | yes (form) | Requests inbox, e.g. `drafts@stiphq.com`. Never Subomi's monitored work address. |
| `PERSONA_NAME`, `CONTACT_EMAIL` | `{{FOUNDER_NAME}}` | no | Optional contact line in the FAQ (persona name and inbox). Never framed as founder or reviewer. |
| `NEXT_PUBLIC_STRIPE_PAYMENT_LINK` | `{{STRIPE_PAYMENT_LINK}}` | yes | $29/month Payment Link, must start with `https://`. |
| `BUSINESS_ADDRESS` | `{{BUSINESS_ADDRESS}}` | no | Postal address for the legal footer. |
| `SITE_URL` | `{{SITE_URL}}` | no | `https://stiphq.com`, used for `og:url`. |
| `NEXT_PUBLIC_INTAKE_ENDPOINT` | `{{INTAKE_ENDPOINT}}` | yes (form) | Leave empty to keep mailto. `https://stiphq.com/api/intake/form` sends the form into the backend pipeline. |
| `STIP_API_ORIGIN` | (new) | no | The backend host's origin. `/api/*` here is rewritten to `<origin>/stip/*`. See `../api/README.md`. |

### The intake form

Same behaviour as the HTML page (DEPLOY.md section 2):

- With no endpoint, pressing "Send my request" checks the fields and opens a filled-in email to
  the reply address in the visitor's mail app.
- Past 1,800 characters the full text is copied to the clipboard and the email body says
  "(paste here)". The panel under the form always shows the full text with a "Copy the text" button.
- An empty request or an unticked redaction box blocks the send and moves focus to the first problem.
- Likely subject addresses and loan or file numbers raise a notice (never a block), in the browser only.
- With `NEXT_PUBLIC_INTAKE_ENDPOINT` set to an `https://` URL, the form POSTs JSON
  (`form, due, email, request, notes, redacted`) there instead. The steps DEPLOY.md lists for that
  switch happen automatically: the endpoint's origin is added to the CSP `connect-src`, the privacy
  line and the hint under the button change, and "Send the draft to" becomes required.

If the reply address isn't configured, the form never opens a mailto; it shows the composed text to copy.

## Security headers

`next.config.ts` sends the same headers as `../site/vercel.json`. The CSP is the same policy, minus
the two Google Fonts origins (fonts are self-hosted by `next/font` now), plus `'unsafe-eval'` in
development only and the intake endpoint's origin when one is set. `/index.html` and
`/samples.html` redirect to `/` and `/samples`, so old links keep working.

## Deploy to Vercel

Not deployed yet. When it is time:

1. In Vercel, **New Project**, import the repo, set **Root Directory** to `web`. The framework is
   detected as Next.js; leave the build settings at their defaults.
2. Add the environment variables above for Production (and Preview if you want previews to work fully).
3. Deploy a preview, check it on a phone and a desktop in light and dark, and send one test request
   to your own inbox.
4. Add the domain `stiphq.com` (and `www` redirecting to the apex), then promote to production.

From the terminal: `cd web && vercel` for a preview, `vercel --prod` for production.

## Checking parity with the HTML site

```bash
# terminal 1: the React build, filled with test values
NEXT_PUBLIC_REPLY_EMAIL=drafts@stiphq.com PERSONA_NAME=Sam CONTACT_EMAIL=sam@stiphq.com \
NEXT_PUBLIC_STRIPE_PAYMENT_LINK=https://buy.stripe.com/test_example \
BUSINESS_ADDRESS="1 Example St, Austin, TX 78701" SITE_URL=https://stiphq.com \
  sh -c 'npm run build && npx next start -p 3200'

# terminal 2: a copy of ../site with the same values filled in, served on 3201
#   (sed the {{...}} placeholders in a scratch copy, then: python3 -m http.server 3201)

OUT=/tmp/stip-shots WIDTHS=390,900,1440 node scripts/compare.mjs
node scripts/intake-e2e.mjs
```

Run `npx playwright install chromium-headless-shell` once first.

## Checking the product app

```bash
# terminal 1: the API, offline (see ../api/README.md)
cd ../api && STIP_SITE_URL=http://127.0.0.1:3000 STIP_ADMIN_EMAILS=subomi@example.com uv run uvicorn app:app --port 8000
# terminal 2: the site, pointed at it
STIP_API_ORIGIN=http://127.0.0.1:8000 npm run build && npx next start -p 3000
# terminal 3
BASE=http://127.0.0.1:3000 OUTBOX=../api/outbox node scripts/app-e2e.mjs
```
