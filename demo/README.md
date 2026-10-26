# How the drafting works

The five files in this folder are **samples**. Every request, address, company and number in them is invented. They show what a reply draft looks like for the five most common kinds of revision request:

| File | Request type |
|---|---|
| `01-comparable-selection.md` | Why these comps, distance, dated sale, sales not used |
| `02-adjustment-support.md` | Support for area, pool, garage and condition adjustments |
| `03-typo-data-mismatch.md` | Clerical mismatches, a missed contract amendment, licence date |
| `04-consider-these-comps.md` | "The agent sent these sales, please consider" |
| `05-uad36-field-question.md` | UAD 3.6 reporting conditions (weights vs commentary, levels, area terms, pool row) |

## Inputs

1. **The request**, pasted as received.
2. **The appraiser's notes**: short, plain answers in their own words ("comp 2 is the only greenbelt sale, see p9"). The tool never pulls in outside market data or comps. Every fact in a draft comes from the request, the notes, or text the appraiser pasted from their own report.
3. **The reply library** (kept on request, once there's some history): the appraiser's past replies, so the wording sounds like them.

## The drafting prompt, in outline

The system prompt gives the model one job: write correspondence. The rules are:

1. **Answer each numbered item separately**, in the same order and numbering as the request.
2. **Use only the facts supplied.** If a fact is missing, insert `[APPRAISER: ...]` and don't guess. Never invent data, paired sales, percentages or page numbers.
3. **Never change, suggest, defend or restate the opinion of value.** Never propose different comps, adjustments, weights or ratings. If the appraiser's notes record a decision (such as "no change"), the draft reports it. If they don't, the draft asks the appraiser to confirm.
4. **Flag independence issues and don't answer them.** If a request asks for a target value, says a value "needs to hit" a number, or pressures for a change outside the permitted actions in Regulation Z (12 CFR 1026.42(c)(3): considering more comps, explaining or substantiating, correcting errors), the draft doesn't answer that item. It marks it `[INDEPENDENCE CONCERN: review before replying]` and notes that a formal reconsideration of value has its own process.
5. **Point to the report, don't repeat it.** Cite the page or section where the answer already sits.
6. **Keep the tone neutral and brief.** No apologising, no arguing with the reviewer, no adjectives about the request.
7. **End with the appraiser's own conclusion and a confirm flag.** Nothing is sent automatically. The appraiser edits, signs and sends.

## Triage step (before drafting)

Each item is sorted into one of four groups, so the appraiser sees the work before the words:

- **Already answered in the report:** cite the page.
- **Quick fix:** a typo or a field.
- **Needs your input:** missing data or a judgment call.
- **Independence concern:** flagged and not drafted.

## Handling report data

Pasted text is used to make the draft and is not used to train any model. Until the self-serve tool ships, every draft (free or paid) is produced with this prompt and then checked line by line against the request and notes before it goes back. Appraisers are asked to remove borrower names, subject addresses and loan numbers first, and Stip deletes the request and draft from its own systems within 7 days of sending the draft. Our email providers keep copies for a limited time, then delete them: up to 30 days for emails we send you, and up to 45 days for emails you send us (see the privacy section of the site). A styled version of these five samples is the site's `/samples` page (`web/app/samples/`).
