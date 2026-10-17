# Stip design spec

This document is binding. Every page, email and document Stip produces follows it. If something you need is not covered here, add it to this file first, in the same voice and with the same precision, then build it.

- **Product:** Stip, a revision-request desk for US residential appraisers. An appraiser pastes or forwards an AMC or lender revision request with a few lines of notes and gets a drafted reply back the same business day. Site: stiphq.com. Sending domain: trystip.com. Neither is bought yet.
- **Visual direction:** A, "The Form" (chosen by Subomi on 17 Oct 2026, from `design/directions.html`). Every page is laid out like the appraiser's own form: black rules, section labels running down the left margin, a comparables-style grid with an outcome column, and the value box hatched out and marked "Appraiser only".
- **The one idea:** the USPAP boundary is a shape. Wherever value could come up, the box is hatched and says "Appraiser only". A sceptical appraiser should read the boundary before reading a sentence.
- **Voice:** plain, exact, appraiser vocabulary (stip, condition, comp, ROV, UAD 3.6, effective date). Short sentences. US English. No hype and no urgency.

Built to this spec: `web/` (the Next.js site, which replaces `site/index.html` and `site/samples.html` and matches them pixel for pixel), `email/draft-ready.html`, `email/welcome.html`.

---

## 1. Principles

Each principle has a test. A page that fails a test is not done.

1. **The page is a form.** Content sits in ruled sections, each with its label running down the left margin (across the top on phones). There are no floating cards, no shadows and no rounded corners.
   *Test:* at 1440 px, every section of the page has a margin label and is bounded by `rule` lines. `border-radius` and `box-shadow` appear nowhere in the CSS (focus rings excepted, see 5.9).
2. **Value is hatched, every time.** Any place where an opinion of value, a reconciliation, comp selection or an adjustment amount could be written is drawn as a hatched cell labelled "Appraiser only". It appears in the hero, in every sample and in the price section.
   *Test:* search each page for "Appraiser only". The hero, each of the five samples and the price section each have one, and each sits on or beside a hatched cell.
3. **Typed entries are blue, labels are black.** Anything the appraiser or Stip would type into the form (sample entries, draft text in grids, `[APPRAISER: ...]` flags) uses `font.typed` in `entry` blue. Printed labels, rules and headings use `ink`. This is how a filled-in form reads.
   *Test:* screenshot a sample row. The condition text and the drafted response are distinguishable from the labels without reading them.
4. **Honest by construction.** No testimonials, user counts, logos, "as seen in", team photos or invented proof. Sample material is labelled "Sample" and "invented" wherever it appears. Quotations from appraisers carry name, credential, state, date and a link to the post.
   *Test:* search the page for quotation marks. Every quotation is either a linked public source or inside a block labelled "Sample".
5. **The AI is said once, early and plainly.** The page says the drafts are written with a language model (Claude) and checked by a person. AI is never the headline and never the selling point.
   *Test:* "AI" and "Claude" do not appear in the H1, the lede or any button label. The disclosure appears above the fold of the How it works section.
6. **Dates are facts.** UAD 3.6 dates are stated with their source. No countdowns, no red, no "only N days left", no exclamation marks.
   *Test:* grep copy for `!` and for `animation`. Zero results.
7. **Colour carries nothing alone.** Groups (Answered, Quick fix, Needs your input, Independence concern) are words in boxes. The hatch is a pattern, never a colour.
   *Test:* switch to greyscale or forced colours. Every group and every hatched cell is still readable.

---

## 2. Reference board

| # | Reference | Take | Avoid |
|---|---|---|---|
| 1 | **The URAR (Form 1004 / 70) and the redesigned UAD 3.6 URAR** | Black rules, small-caps labels, vertical section names in the left margin, a form number and "Page 1 of 1" footer. | GSE names, logos, form numbers or anything that suggests we are a GSE or that our page is an official form. Our footer says "Stip Form ST-1". |
| 2 | **The sales comparison grid** | Feature / description / outcome columns, narrow right-hand result column, summary row at the bottom. Our condition grid is this grid. | Dollar adjustment columns. We never show adjustment amounts as our output. |
| 3 | **The reconciliation box** | The box we never touch. Hatched, labelled "Appraiser only". | Any number inside it, ever, even in a sample. |
| 4 | **A revision response addendum** | Restate the condition, then the response. Signature, state certification number and date as blank lines at the end. | Our brand inside the reply text. The reply belongs to the appraiser. |
| 5 | **Typed entries in form software** | Monospace, blue, as if typed into a field. | Fake screenshots of a la mode, ACI or ClickFORMS. |
| 6 | **Vendor and AMC sites (a la mode, ACI, Mercury Network)** | Nothing visual. Their guarantee and plain pricing. | Navy and white corporate sans, product screenshots, "seamless", "optimized". That look reads as the AMC side. |

---

## 3. Tokens

All values here are the only allowed values. No raw hex, font, size or spacing in page code outside the `:root` token blocks. The email is the exception (section 8).

### 3.1 Colour

Light is the default. Dark follows `prefers-color-scheme: dark`. There is no toggle on the public pages. Define tokens on `:root`, redefine under `@media (prefers-color-scheme: dark) { :root:not([data-theme="light"]) { ... } }` and again under `:root[data-theme="dark"]`, so a toggle can be added later without new CSS.

| Token | Light | Dark | Use |
|---|---|---|---|
| `desk` | `#ECECE6` | `#0B0B0A` | Page background behind the sheet (visible above 760 px) |
| `paper` | `#FFFFFF` | `#161615` | The form sheet, fields, buttons' text on `ink` |
| `tint` | `#F2F2EE` | `#1F1F1D` | Margin label column, grid header rows, summary rows |
| `ink` | `#111111` | `#EDEDE8` | Body text, headings, primary button fill, the hatch lines |
| `ink2` | `#4B4B47` | `#A9A9A3` | Labels, captions, sources, metadata |
| `rule` | `#111111` | `#E2E2DC` | Section rules, sheet border, field borders, checkbox borders |
| `rule2` | `#C6C6C0` | `#3B3B38` | Hairlines between rows and cells inside a section. Decorative only, never a field border |
| `entry` | `#1B3B8C` | `#A3BBFF` | Typed entries, `[APPRAISER: ...]` flags, links in body copy, the focus ring |

The primary button is `ink` fill with `paper` text, so it inverts cleanly in dark mode. There is no accent colour beyond `entry`.

**Computed contrast** (WCAG 2.x relative luminance, computed with a script, not by eye):

| Pair | Light | Dark | Needs |
|---|---|---|---|
| `ink` on `paper` | 18.88 | 15.42 | 4.5 |
| `ink` on `tint` | 16.82 | 14.06 | 4.5 |
| `ink` on `desk` | 15.92 | 16.77 | 4.5 |
| `ink2` on `paper` | 8.76 | 7.67 | 4.5 |
| `ink2` on `tint` | 7.81 | 6.99 | 4.5 |
| `entry` on `paper` | 10.24 | 9.58 | 4.5 |
| `entry` on `tint` | 9.12 | 8.73 | 4.5 |
| `paper` on `ink` (button label) | 18.88 | 15.42 | 4.5 |
| `rule` on `paper` (field border) | 18.88 | 13.92 | 3.0 |
| `rule2` on `paper` | 1.72 | 1.61 | decorative only |

### 3.2 Type

Two Google Fonts, both SIL Open Font License, loaded with `display=swap` and `preconnect`:

```
https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@62..125,400..800&family=IBM+Plex+Mono:wght@400;500&display=swap
```

| Role | Stack |
|---|---|
| `font.form` (everything printed) | `"Archivo", "Helvetica Neue", Helvetica, Arial, sans-serif` |
| `font.typed` (entries, requests as received, flags) | `"IBM Plex Mono", ui-monospace, Menlo, Consolas, "Courier New", monospace` |
| `font.email` | `Arial, Helvetica, sans-serif` (typed parts: `"Courier New", Courier, monospace`) |

Archivo is a grotesque with a width axis. Condensed widths (75 to 85%) give the tight, all-caps form labels; normal width (100%) is for reading. If Archivo fails to load, Helvetica and Arial are what the URAR is set in, so the fallback is on-brand.

| Token | Font | Desktop size / line | 390 px | Weight | Width | Tracking | Use |
|---|---|---|---|---|---|---|---|
| `type.display` | form | 64 / 62 | 42 / 42 | 800 | 76% | -0.005em | The one H1 per page |
| `type.h2` | form | 36 / 38 | 28 / 30 | 800 | 80% | 0 | Section headings |
| `type.h3` | form | 20 / 25 | 19 / 24 | 700 | 85% | 0 | Step titles, sample titles, FAQ questions |
| `type.price` | form | 56 / 56 | 48 / 48 | 800 | 75% | 0 | $0, $29 |
| `type.label` | form | 13 / 16 | 13 / 16 | 600 | 85% | +0.1em, uppercase | Field labels, column headers, eyebrows |
| `type.margin` | form | 13 / 13 | 13 / 13 | 700 | 80% | +0.16em, uppercase | Vertical section labels |
| `type.button` | form | 15 / 15 | 15 / 15 | 700 | 85% | +0.06em, uppercase | Buttons |
| `type.body` | form | 17 / 27 | 17 / 27 | 400 | 100% | 0 | Running text |
| `type.small` | form | 15 / 23 | 15 / 23 | 400 | 100% | 0 | Captions, sources, footnotes |
| `type.typed` | typed | 15 / 24 | 14 / 22 | 400 | n/a | 0 | Entries, requests, drafts inside grids |
| `type.footer` | form | 13 / 17 | 13 / 17 | 500 | 100% | +0.03em | The form footer line |

Rules: body text is never under 17 px. Nothing on a page is under 13 px. Sizes are written in rem (1rem = 16 px) so browser zoom works. Headings use `text-wrap: balance`, body uses `text-wrap: pretty`. Reading measure is at most 40em (about 68 characters). Use `font-variant-numeric: tabular-nums` in grids and prices.

### 3.3 Spacing, size and lines

- **Spacing scale:** 4, 8, 12, 16, 24, 32, 48, 64, 96 px. Nothing else.
- **Page gutter:** 16 px up to 759 px wide (the sheet runs edge to edge, no side border), 24 px from 760 px, 40 px from 1100 px.
- **Sheet:** 1200 px maximum, centred on `desk`, 2 px `rule` border.
- **Margin label column:** 44 px wide on desktop, `tint` fill, 1 px `rule` on its right.
- **Section padding:** 32 px 40 px on desktop, 24 px 16 px on phones.
- **Lines:** 2 px `rule` for the sheet border, the header base and the hero base. 1 px `rule` between sections and around boxes and fields. 1 px `rule2` between rows and cells inside a box.
- **Radius:** 0 everywhere.
- **Hit targets:** 44 × 44 px minimum. Buttons are at least 48 px tall.
- **Hatch:** `repeating-linear-gradient(135deg, var(--ink) 0 1px, transparent 1px 7px)`. In checkboxes the period is 4 px. The hatch is always paired with the words "Appraiser only" in a `paper` label box sitting on it, so text never sits directly on the lines.

### 3.4 Breakpoints

| Name | Width | What changes |
|---|---|---|
| phone | up to 759 px | Sheet edge to edge. Margin labels run across the top of each section, left aligned, on `tint`. Nav collapses to the brand and one button. All grids stack. Buttons full width. |
| tablet | 760 to 1099 px | Sheet with border. Vertical margin labels. Hero stacks (text, then the value box). Grids keep columns where they fit, else stack. |
| desktop | 1100 px and up | Hero in two columns (1.2 : 1). Steps in 3 columns, groups in 4, price in 3. Condition grid in 4 columns. |

### 3.5 Elevation and motion

- No shadows. Depth comes from rules only.
- Motion: none on its own. Buttons change fill on hover in 120 ms. Smooth scroll to anchors only when `prefers-reduced-motion` is not set. No entrance animations, no spinners.

---

## 4. Layout

```
desktop (1100 px and up)
 desk ───────────────────────────────────────────────────────────────
 ┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
 ┃ STIP │ Revision response desk · for US residential appraisers │ FILE # yours ┃
 ┣━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┫
 ┃ HOW IT WORKS  SAMPLES  BOUNDARY  PRICE  FAQ  PRIVACY     [FREE DRAFT] ┃
 ┠──┬────────────────────────────────────────────────────────────────┨
 ┃ T│ eyebrow                         │ ┌ Filled by Stip, edited by you ┐ ┃
 ┃ H│ H1 (three lines)                │ │ Cond. 1  typed entry          │ ┃
 ┃ E│ lede                            │ └───────────────────────────────┘ ┃
 ┃  │ [GET A FREE DRAFT] [SAMPLES]    │ ┌ Reconciliation ───────────────┐ ┃
 ┃ D│ price line                      │ │ Indicated value $ ////////////│ ┃
 ┃ E│                                 │ │ APPRAISER ONLY                │ ┃
 ┃ S│                                 │ └───────────────────────────────┘ ┃
 ┃ K│                                 │   boundary sentence               ┃
 ┠──┼────────────────────────────────────────────────────────────────┨
 ┃ U│ UAD 3.6 dates as a three-row dated table                         ┃
 ┠──┼────────────────────────────────────────────────────────────────┨
 ┃  │ ... one ruled section per topic ...                              ┃
 ┠──┴────────────────────────────────────────────────────────────────┨
 ┃ Stip Form ST-1 · October 2026                         Page 1 of 1 ┃
 ┗━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛

phone (390 px)
  STIP                       [FREE DRAFT]
  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  THE DESK                 ← label on tint, across the top
  eyebrow / H1 / lede
  [GET A FREE DRAFT]        ← full width
  [SEE FIVE SAMPLE REPLIES]
  Filled by Stip box
  Reconciliation box (hatched, Appraiser only)
  ──────────────────────────────────────
  WHY NOW
  ...
```

Section order on the landing page (`web/app/page.tsx`): The desk (hero), Why now (UAD 3.6), In their words (quotes), How it works (steps, groups, the AI disclosure), Sample (one sample in the grid, link to all five), Boundary (does / never / Reg Z / about the AI), Free draft (intake form), Price, FAQ, Privacy, Terms. Footer line, then the legal footer.

---

## 5. Components

### 5.1 Header

Three cells in one row, 2 px `rule` underneath: the wordmark "STIP" (`type.display` weight at 22 px, width 75%, tracking +0.08em, uppercase), the form line "Revision response desk · for US residential appraisers" (`type.label`, `ink2`), and a "File #" box (label plus `font.typed` entry "yours"). On phones the form line hides and the File # box is replaced by the primary button.

### 5.2 Nav

One row under the header, 1 px `rule` underneath, `type.label` in `ink`, links underlined only on hover and focus. The primary button sits at the right end. Hidden on phones (the sections are short enough to scroll, and the header keeps the one button).

### 5.3 Section with margin label

`display:grid; grid-template-columns: 44px minmax(0,1fr)`. The label cell uses `writing-mode: vertical-rl; transform: rotate(180deg)` so it reads bottom to top, like the URAR. `type.margin`, `tint` fill. The section body has an `id` for anchors and an `h2`. On phones the label becomes a horizontal strip across the top, 1 px `rule` underneath. The label text is also the section's accessible name (`aria-labelledby` points at the `h2`; the margin label is `aria-hidden="true"` because the `h2` carries the meaning).

### 5.4 Box with label

A 1 px `rule` box. The label strip on top uses `type.label` on `tint` with a 1 px `rule` underneath. Inside, entries are rows: a key cell (`type.label`, `ink2`, 1 px `rule2` on its right, 96 px wide) and a value cell in `font.typed`, `entry`.

### 5.5 The condition grid

The comparables grid, reused for revision requests.

| Column | Width (desktop) | Content |
|---|---|---|
| No. | 48 px | Item number or letter, `type.h3`, centred |
| Condition, as received | 1fr | `font.typed`, `ink` |
| Group | 168 px | One group tag (5.7) |
| Drafted response | 1.4fr | `type.small` in `ink`, `[APPRAISER: ...]` flags in `font.typed` `entry` with a 1 px `entry` underline |

Header row on `tint` in `type.label`. Rows separated by 1 px `rule2`. A summary row at the bottom on `tint` counts items per group (`type.h3` figures, tabular). The last row of every grid is the value row: "Opinion of value" label, then a hatched cell carrying a `paper` box "Appraiser only. Not read, suggested or written by Stip." Under it, a signature strip: Appraiser signature, State certification #, Date of response, each a labelled blank cell 48 px tall.

On phones the header row hides. Each row becomes: number in a 40 px column spanning two rows, the condition, then the group tag under it, then the response full width under a dashed `rule2`.

### 5.6 The hatched value box

The signature element. A box labelled "Reconciliation" with two rows ("Indicated value by sales comparison approach $", "Opinion of market value, as of the effective date $"), each a label cell and a hatched cell (34% wide). Below, a full-width strip: "Appraiser only. Never read, suggested or written by Stip." in `type.label`, `ink`. It has `role="img"` with an `aria-label` that says the same thing, so screen readers get the meaning and skip the decoration.

### 5.7 Group tags

Four words in square 1 px `rule` boxes, `type.label`, never colour-coded:

| Group | Tag | Fill |
|---|---|---|
| Already answered in your report | `Answered, p. 9` (with the page) | `paper` |
| Quick fix | `Quick fix` | `paper` |
| Needs your input | `Needs your input` | `paper` |
| Possible independence concern | `Appraiser only` | `ink` fill, `paper` text, and the cell around it is hatched |

### 5.8 Buttons

Square, 48 px minimum height, `type.button`, padding 0 20px, 2 px border.

| Kind | Fill | Text | Border | Hover |
|---|---|---|---|---|
| Primary | `ink` | `paper` | `ink` | `entry` fill and border, `paper` text |
| Secondary | transparent | `ink` | `rule` | `tint` fill |

One primary per section at most. Labels name the task: "Get a free draft", "Send my request", "Become a founding member", "See all five samples". On phones buttons are full width and stack with 8 px between.

### 5.9 Form fields

- Field: a labelled box like a form cell. Label above in `type.label`, `ink`, with a hint under it in `type.small`, `ink2`. The input is `paper` with a 1 px `rule` border, 0 radius, `font.typed` at 16 px minimum (so iOS does not zoom), 12 px 14 px padding, `entry` text colour.
- Textareas start at 10 rows for the request and 5 for notes, resize vertically only.
- Checkbox: 22 px square, 1 px `rule` border, checked state is an `ink` X in `font.typed`. The whole label row is the hit target.
- Radios for the form type (UAD 3.6, UAD 2.6, Not sure) sit in a row of three bordered cells, like form check boxes.
- Focus ring on every interactive element: `outline: 3px solid var(--entry); outline-offset: 2px`. Never removed.
- Required fields are marked with the word "Required" in the label, never only an asterisk.
- Errors: the word "Check:" plus the message, in `ink` on `tint` with a 2 px `ink` left rule, linked with `aria-describedby`. No red.
- The identifier check (5.10) is a notice, never a block.

### 5.10 Identifier check

Under the request field. When the pasted text contains something that looks like a street address or a loan or file number, a notice lists the matches and says: "If this is the subject property or the loan, replace it with [subject] or [loan]. Comparable addresses are fine to leave in." It runs in the browser only.

### 5.11 Checklist ("It never")

A list with 13 px square boxes. "It does" boxes carry an X in `entry`. "It never" boxes are hatched at the 4 px period.

### 5.12 Quotations

A 1 px `rule2` box with a 3 px `ink` left rule. Quote in `type.body`; citation in `type.small` `ink2`: name, credential, state, month and year, linked source. Spelling is kept as posted.

### 5.13 Footer

Two parts. The form footer line inside the sheet: "Stip Form ST-1 · October 2026" left, "Page 1 of 1" right, `type.footer`, `ink2`. Then, outside the sheet on `desk`, the legal footer in `type.small`: business name, `{{BUSINESS_ADDRESS}}`, `{{REPLY_EMAIL}}`, "Not affiliated with Fannie Mae, Freddie Mac, The Appraisal Foundation or any AMC."

---

## 6. Signature details

These make it Stip. Keep all of them.

1. Vertical margin labels, bottom to top, on `tint`.
2. The hatched reconciliation box with "Appraiser only", in the hero, in every sample and in price.
3. Typed entries in blue mono, so samples look filled in.
4. The form footer "Stip Form ST-1 · October 2026 · Page 1 of 1".
5. The blank signature strip at the end of every sample reply: the appraiser signs, Stip never does.
6. The "File #" cell in the header, typed "yours".

---

## 7. Imagery and icons

- No photography, no illustration, no stock, no house icons, no robots, no sparkles.
- No icons. Group tags, checkboxes and the hatch are the only graphic devices, all drawn in CSS.
- Favicon: an inline SVG square with a 2 px border and diagonal hatch in the lower half, "S" in the top half. Black on white.
- No Open Graph image until the domain is bought; `og:title` and `og:description` are set.

---

## 8. Emails

- Tables for layout, inline CSS, `font.email`. 600 px maximum width, single column, fluid below 600 px.
- Colours are the light tokens inlined. A `<style>` block with `@media (prefers-color-scheme: dark)` re-colours for clients that support it (Apple Mail, iOS Mail, Outlook for Mac). Clients that invert (Gmail apps, Outlook.com) must still produce readable pairs, so use only `#111111`, `#4B4B47`, `#1B3B8C` text on `#FFFFFF` or `#F2F2EE`, and borders in `#111111` or `#C6C6C0`.
- `<meta name="color-scheme" content="light dark">` and `<meta name="supported-color-schemes" content="light dark">` are set.
- No images. The hatch cannot be relied on in email, so the value box is a 2 px bordered cell with the words "Appraiser only" in bold caps. It still appears in every draft email.
- A hidden preheader states the purpose in one line.
- The header is a two-cell table: "STIP" wordmark and the form line. The footer carries the form line "Stip Form ST-1", `{{BUSINESS_ADDRESS}}`, the contact address and the opt-out or cancel line.
- The draft text in an email is the appraiser's: no Stip branding inside it, and `[APPRAISER: ...]` flags in bold `#1B3B8C`.
- Subject lines say what is inside: "Your draft reply: 4 items, 1 flag for you".
- Cold outreach is not HTML. It stays plain text in `outreach.md`.

---

## 9. Copy rules

- US English: "license", "color", dates as "Nov 2, 2026" in tables and "November 2, 2026" in sentences.
- Use the appraiser's terms: stip, condition, revision request, comp, ROV, UAD 3.6, URAR, effective date, addendum, workfile.
- Say "drafted reply" or "draft". Never say Stip "appraises", "reviews", "supports a value" or "defends" anything.
- Say "same business day" only with the cutoff next to it.
- Say "coming" only for the self-serve paste-and-draft tool and the firm plan, and nowhere else.
- Never: "AI-powered" in a headline, "revolutionize", "seamless", "optimize", "unlock", "supercharge", "10x", "workflow", "users".
- No em dashes. No slogans of the form "X, not Y". No exclamation marks. No emoji.

---

## 10. Do and don't

| Do | Don't |
|---|---|
| Hatch every place value could be written, with "Appraiser only" on it | Put a number, even a sample one, inside the value box |
| Keep the page black, white and one blue | Add an accent colour, a gradient or navy |
| Run margin labels bottom to top on desktop, across the top on phones | Rotate labels on phones, or drop them |
| Use blue mono for typed entries only | Set headings or labels in mono or blue |
| Label every sample "Sample" and "invented" | Show sample figures where they could read as statistics |
| Say "drafted with Claude, checked by a person" once, early | Lead with AI, or hide it |
| Keep corners square and lines 1 or 2 px | Round corners, add shadows or cards |
| Name the one person behind it | Invent a team, logos or testimonials |
| Test at 390 px and 1440 px, light and dark | Ship after checking one theme |

---

## 11. The product app (added 17 Oct 2026)

The signed-in desk under `web/app/(app)/` follows every rule above. What is specific to it:

### 11.1 Sheet and form numbers

- Same sheet, header, rules and legal footer as the site (`components/app/AppSheet.tsx`). The form line names the page ("Revision response desk · your desk"). The File # cell holds the appraiser's forwarding name (e.g. `dana-7k2`), typed blue.
- Nav: Desk, Library, Settings, Review queue (admin only), a secondary "Sign out" button, and one primary "New request" at the right end. On phones the nav stays visible and wraps; it is the only way between pages.
- Footer form numbers: `Stip Form ST-2` for the appraiser's pages (Desk, Request, Library, Settings, Sign in), `Stip Form ST-3` for the admin review pages. "Page 1 of 1" as on the site.
- App pages are `noindex`.

### 11.2 Pages

| Page | Sections (margin labels) |
|---|---|
| `/login` | Sign in: one email field, "Email me a sign-in link". The emailed link opens `/login?token=...`, which signs in (the page posts the token, so link scanners can't use it up). |
| `/dashboard` | Your desk (forwarding address, membership box, the hatched Reconciliation box with the redaction sentence beside it); New request (the paste form: request 10 rows, notes 5 rows, form radios, due field, "Send for drafting"); Requests (ruled table). |
| `/dashboard/request?ref=` | Request (status strip, Copy the reply, Save reply to library, Delete now); Removed (what was removed before drafting: kind, token, original); Reply (the condition grid with the hatched value row and the blank signature strip, only after a person approved and sent it); As sent in. After deletion, one "The text is gone." section. |
| `/library` | Library (saved replies, each opens in a `details`), Add a reply (paste form), Past requests. |
| `/settings` | Settings (first name, standing notes), Account (plan, billing, sign out everywhere). |
| `/admin` | Review queue (cutoff strip, open count, oldest age, overdue/blocked/failed counts, the queue table), Alerts, This week, Accounts, Activity. |
| `/admin/request?ref=` | Review (meta strip, value-check result, actions), Edit (opening, one bordered block per item, closing), Preview (the grid as the appraiser will receive it), Source (what the model saw, with the token table), Close. |

### 11.3 New components

- **Ruled table** (`App.module.css .table`): the comparables grid as a table. Header row on `tint` in `type.label`, `rule2` hairlines, tabular figures. On phones it scrolls sideways inside a focusable, labelled region.
- **Strip**: a row of labelled cells, like the grid's meta row. Values in typed blue; counts in `type.price` proportions at 28 px.
- **Status tag**: words in a 1 px box, like the group tags. Dashed border for "not final" (In review, Due in ...), solid for done, `ink` fill for the states that need Subomi now (Blocked: value, Draft failed, Overdue). Never colour.
- **Hatched banner**: the blocked state. A hatched frame with a `paper` box on it, headed "Blocked by the value check", listing each finding (where, rule, the excerpt). Wherever value is at stake, the hatch appears; this is principle 2 applied to the review.
- **Notice**: as the form's notice (2 px `ink` left rule on `tint`). Errors start "Check:".

### 11.4 Notice email (`email/notice.html`)

For the short transactional emails the API sends: sign-in link, request received, draft delayed, free draft used, payment failed, nothing to draft, a closed request. Same shell as `draft-ready.html` (header, form footer line, legal footer). One labelled box: the title on `tint`, optional key/value rows (Request, Received, Due back) in typed blue, then plain paragraphs. At most one primary button, always followed by "Or paste this link". Subjects say what is inside ("Got it: ST-1042, due Oct 21, 2026, 5:00 pm CT").

`draft-ready.html` gained one slot, `{{REDACTION_NOTE}}`, in the sign-off: "Before drafting, Stip removed 1 subject address and 1 loan or file number from what the AI model saw. They are restored in the reply above."
