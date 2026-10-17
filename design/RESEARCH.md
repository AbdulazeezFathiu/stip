# Revision Desk: design research

Design pass step 1, 17 Oct 2026. Feeds the three directions in `directions.html`.

The kit files (`BRIEF.md`, `site/`, `demo/`, `outreach.md`) did not exist when this pass ran, so product facts and copy come from `~/Desktop/web-niche-research/02_solo_professionals.md` (candidate 2) and the brief given to this pass. "Revision Desk" is a working name taken from the research ("a revision desk web app"). Swap it when the kit names the product.

## 1. The buyer's world

**Who:** US licensed and certified residential appraisers, mostly solo. About 87,400 active credentials on the ASC National Registry (8 Oct 2026), down from 121,407 in 2007. Many have 20 or 30 years in. They are paid per report, often through an appraisal management company (AMC), and the AMC holds payment until revisions are cleared. Revision requests ("stips", "conditions") are unpaid work, and the profession resents them. Many are openly hostile to AI that "appraises".

### Documents and objects they handle

| Object | What it looks like | What we can borrow |
|---|---|---|
| **URAR, Fannie Mae Form 1004 / Freddie Mac Form 70** | Black ink on white, Helvetica at tiny sizes, everything boxed. Section names (SUBJECT, CONTRACT, NEIGHBORHOOD, SITE, IMPROVEMENTS, SALES COMPARISON APPROACH, RECONCILIATION) run vertically down the left margin. Footer: "Freddie Mac Form 70 March 2005 / Fannie Mae Form 1004 March 2005", page "1 of 6" | Black rules, small caps labels, vertical section labels, the form footer as a page footer. The look they read faster than any brand |
| **Sales comparison grid** | FEATURE / SUBJECT / COMPARABLE SALE #1 #2 #3, each split into DESCRIPTION and "+(-) $ Adjustment". Rows for GLA, condition C1 to C6, quality Q1 to Q6, actual age. Closes with Net Adj. %, Gross Adj. %, Adjusted Sale Price | A grid with a narrow right-hand "result" column is the native layout. Our conditions list can use it: description left, outcome right |
| **Reconciliation box** | "Indicated Value by Sales Comparison Approach $", then "this is my opinion of the market value ... as of [effective date] ... is $" | The one box we must never touch. Showing it hatched out is the USPAP boundary made visible |
| **New URAR under UAD 3.6** | Redesigned, dynamic form delivered as MISMO 3.6 XML. Mandatory for new GSE submissions on 2 Nov 2026. Field count goes from roughly 200 to over 1,600 required or conditional fields. Adds sections for revision history and reconsideration of value | "Revision history" is now part of the form itself, so a desk that keeps a clean revision log fits the new form exactly |
| **Revision request from an AMC** | Arrives in a portal (Mercury Network, Anow, the AMC's own) or by email. Numbered conditions in plain text, often pasted from the underwriter: "Please comment on...", "Please provide one additional closed sale within 6 months and 1 mile...", "Please verify year built". Due in 24 or 48 hours | Courier-like pasted text, numbered conditions, a due time. The input of the product is a real artefact we can show exactly |
| **Revision response addendum** | The appraiser's reply goes into the report as an addendum: "Revision Request #2, dated...", each condition restated, then "Appraiser's response:". Signed and dated | Restate, respond, sign. A letter structure they already write |
| **Reconsideration of Value (ROV)** | Formal request to reconsider value, since 2024 handled under GSE ROV policy with the appraiser's response included in the report | The thing our tool must refuse to draft reasoning for. Flagged and left to the appraiser |
| **Signature and certification page** | Appraiser name, signature, "State Certification #", state, expiration date, effective date of appraisal, 25 certification statements | Credential line as a signature block; they read state cert numbers as identity |
| **Sketch** | Floor plan on a grid, GLA in square feet, area calculations table | Graph-paper grid, square footage in tabular figures |
| **Photo addendum** | "Subject Front / Subject Rear / Street Scene", three photos per page, captions in caps | Labelled frames. Mislabelled photos are a top stip, which makes a good demo condition |
| **Engagement letter and AMC fee schedule** | Turn time, fee, "revisions included", independence statement | The independence statement (appraiser independence requirements) is the legal backbone of the boundary |
| **USPAP book** | The Appraisal Foundation's edition, now in its 2024 edition, effective until updated. Ethics Rule, Confidentiality, Scope of Work, Standards 1 and 2 | The rule they quote. "Confidentiality" matters: borrower names in a request are confidential, so redaction is a trust feature |
| **Work file** | Everything that supports the report, kept five years | The library of past replies is effectively the appraiser's own work file of comments |

### Vocabulary (use theirs, exactly)

Stips, conditions, revision request, ROV (reconsideration of value), underwriter, AMC, lender, client, intended user, URAR, 1004, UAD 3.6, MISMO, UCDP, SSR, GSE, comps, grid, adjustments, GLA, site, view, C1 to C6, Q1 to Q6, effective date, report date, addendum, commentary, canned comments, work file, USPAP, Scope of Work, Confidentiality, appraiser independence, "value", "opinion of value", "assignment results", Certified Residential, Licensed Residential, state cert number, E&O.

Words to avoid: "valuation AI", "AVM", "automate your appraisals", "users", "workflow", "seamless", "unlock", "supercharge", "AI-powered" as a headline, "optimize", "operating system". Never say the tool "appraises", "reviews" a report for value, or "supports" a value.

### Colours and type they live with

- The form: black on white, Helvetica and Arial at 6 to 8 pt, hairline boxes, all-caps labels. Nothing else in their day carries as much authority.
- Their software: a la mode TOTAL, ClickFORMS, ACI. Windows desktop, grey and blue chrome, dense.
- The industry's marketing: navy and white sans almost everywhere (Appraisal Institute, Appraisal Buzz, ACI, Mercury Network). It reads as corporate and, for this buyer, as the AMC side.
- Their own websites: small-firm sites, often dated, often with a state map, an address and a phone number. Letterhead and printed business cards are still normal.
- Paper they still handle: manila folders, clipboards, inspection sheets, printed comp sheets from MLS.

## 2. Landing pages they already trust (or know)

Fetched 17 Oct 2026 unless marked.

| # | Page | URL | Does well | Does badly |
|---|---|---|---|---|
| 1 | a la mode (TOTAL) | https://www.alamode.com | Headline names the deadline: "Tackle UAD 3.6 with TOTAL". Free 30-day trial. Named testimonials with company names. Dedicated UAD 3.6 resources | Scale claims we can never make ("trusted by more appraisers than all other vendors combined"). Multi-monitor product shots |
| 2 | Bradford Technologies (ClickFORMS, NightHawk) | https://www.bradfordsoftware.com | Headline says their one focus is appraisers. 39 years in the business, 100-day money-back guarantee, support seven days a week. Positions itself as a small, loyal vendor against conglomerates | Corporate dark navigation, product screenshots. The useful lesson is the guarantee and the loyalty framing |
| 3 | ACI (First American) | https://www.aciweb.com | "The Appraiser's Choice". Named testimonial with the appraiser's firm. Puts the UAD 3.6 policy news on the homepage | Blue-and-white enterprise look; a big parent company is the selling point, which we cannot borrow |
| 4 | Appraisal Inbox | https://www.appraisalinbox.com | "Since 2013" and seven testimonials with company names and links. Before and after framing (spreadsheets to one system) | "The Operating System for Appraisers" is tech-company language. Icon grid of features. No price |
| 5 | Anow | https://www.anow.com | Feature-specific headline about one-click UAD 3.6 export. Concrete, deadline-led | Little else to read for a cold visitor |
| 6 | Mercury Network (Cotality) | https://www.cotality.com/platforms/mercury-network | Clear regulatory disclaimers about what the platform does and does not do | It is the lender and AMC side: "seamless connectivity, optimized valuations", stock couple photo, per-transaction cost stats. Anything that looks like it will read as the enemy's tool |
| 7 | Appraisers Blogs | https://appraisersblogs.com | Text-first, independent, sides with appraisers on AMC conduct and UAD 3.6. Trusted because it argues with the institutions | Plain to the point of dated. The trust comes from the voice, which is the lesson |
| 8 | Appraisal Buzz | https://www.appraisalbuzz.com | Trade publication with a human tone. Ran "Artificial Intelligence Will Not Replace Appraisers", which is the stance our buyer wants to hear | Navy and white, cluttered with sections and ads |
| 9 | Appraisal Institute | https://www.appraisalinstitute.org | Designations (MAI, SRA) and ethics standards in plain view. Institutional authority | Stock headshots and classroom photos, navy and white. Feels like an association, which a new tool must not imitate |
| 10 | George Dell, Valuemetrics | https://www.valuemetrics.info | One named expert, his own methods (EBV, TAAR), a personal approach to education. Trusted because a person stands behind it | Blue corporate template; no price on the homepage |
| 11 | McKissock, "Getting Started with AI for Appraisers" (403 for me, read via search snippet) | https://www.mckissock.com/blog/appraisal/getting-started-with-ai-for-appraisers/ | The largest CE provider names "drafting professional responses to reconsideration of value requests" as a fair use of AI, with the USPAP duties spelled out (Confidentiality, Competency, the appraiser's responsibility for every word) | Only a blog post. It gives us the language for the boundary |
| 12 | AppraisersForum | https://appraisersforum.com | Where the buyer speaks plainly: "if we give our agency over to AI, we are not appraising, and we are not following USPAP" | Default forum styling. Not a model to copy, only the voice to respect |

What the trusted ones share: **they say who they are, how long they have been around or who stands behind them, and what the appraiser gets, in plain language, often with a guarantee.** The ones that feel risky use lender language ("optimized valuations"), cost-per-transaction stats and stock photos. Almost every vendor uses navy and white, so a page that looks like the form itself, or like good correspondence, stands apart without looking like a startup.

## 3. Trust signals for a cold, sceptical appraiser

**They respond to:**
- The boundary stated first and drawn on the page: the desk never reads, suggests or discusses value, comps selection, adjustments or reconciliation. Anything that asks for a value outcome is flagged and left blank.
- "You sign everything." Every draft is editable, nothing is sent from the tool.
- Their own words: replies are built from comments they have already written, so the voice is theirs and the reasoning is theirs.
- Confidentiality handled: redact borrower names and addresses before pasting, the desk only needs the conditions and page references, files deleted after 7 days.
- A real sample: a real-looking revision request and the reply it produces, visible without signup.
- The price written once: $29 a month, cancel from the account page. A refund promise in plain words.
- A named person with a reachable address and phone. A small-vendor stance like Bradford's ("one focus").
- Correct vocabulary: stips, ROV, GLA, C3/Q4, UCDP, effective date. One wrong term ("valuation report" for the URAR) loses them.
- UAD 3.6 and 2 Nov 2026 stated calmly, as a fact they already know.

**They get suspicious of:**
- "AI" as the headline, robots, sparkles, "magic". Anything implying the tool forms opinions.
- Lender or AMC language: "optimize", "efficiency", "turn times", "scale". It sounds like the side that sends the stips.
- Startup look: gradients, dark hero with glowing UI, rounded pill buttons, emoji.
- Stats, user counts, logos and testimonials a new product cannot have.
- Uploading full reports with borrower data to an unknown company.
- Urgency tactics around UAD 3.6 ("only 16 days left!").

## 4. The AI-slop list (do not ship any of these)

- Purple or blue gradients, gradient text, glow.
- Floating blobs, glassmorphism, frosted cards.
- Generic dashboard screenshots with fake charts.
- Emoji bullets, sparkle icons, magic wands, robot heads.
- Stock photos of smiling people, couples outside a house, a man with a clipboard and hard hat.
- Inter-only typography.
- "Revolutionize your workflow", "AI-powered appraisal assistant", "10x faster".
- Fake logos ("as used by appraisers at..."), fake testimonials, invented counts.
- Three-column icon feature grids.
- Navy-and-white corporate sans with a house icon: the industry default, and the AMC's look.

## 5. What this means for the directions

Three different answers to "a stranger lands on this and believes someone who respects the craft made it":

- **A. The Form.** The page is laid out like the URAR: black rules, vertical section labels, a grid with an outcome column. The reconciliation box is hatched out. Fluency shown before a word is read.
- **B. The Letter.** The product's output is correspondence, so the page is a well-made letter on good paper: serif, single column, margin notes showing which of your past comments each paragraph came from.
- **C. The In-tray.** Revisions are paperwork to be sorted. Manila, rubber stamps, four bins, and a red "Value: yours" stamp on anything the desk will not touch.
