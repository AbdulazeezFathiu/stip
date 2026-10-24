import type { ReactNode } from "react";
import type { Meta, Summary } from "@/components/ConditionGrid";
import s from "./page.module.css";

/* The five invented samples from site/samples.html, as data. Every request, address,
   company and number is invented. The value box is never filled in. */

export type Row = { n: string; condition: string; group: string; response: ReactNode };

export type Sample = {
  id: string;
  label: string;
  jump: string;
  eyebrow: string;
  title: string;
  meta: Meta;
  srcJob?: ReactNode;
  received: string;
  notes: string[];
  opening: string;
  rows: Row[];
  closing?: ReactNode;
  summary: Summary;
  didNot: string[];
};

export const SAMPLE_INTRO =
  "Sample. The request, property, AMC, people and figures below are invented to show the kind of draft Stip produces. They are not from a real assignment. The subject address is replaced with [subject], as we ask you to do. Comparable addresses stay.";

const flag = (t: string) => <span className="flag">{t}</span>;

export const SAMPLES: Sample[] = [
  {
    id: "s1",
    label: "Sample 1",
    jump: "1. Comparable selection",
    eyebrow: "Sample 1 · Why these comps, distance, a dated sale, sales not used",
    title: "Comparable selection",
    meta: {
      request: "Revision #1",
      client: "Sample Valuation Services (AMC)",
      subject: "[subject], Sampleton, TX",
      loan: "SAMPLE-1001",
      form: "URAR",
    },
    received: `From: Review Desk, Sample Valuation Services (AMC)
Loan: SAMPLE-1001   Subject: [subject], Sampleton, TX 75000
Revision request #1. Please address all items and return within 24 hours.

1. Comparable 2 is located 1.38 miles from the subject. Neighborhood boundaries indicate a 1 mile radius. Please explain why closer sales were not utilized.
2. Comparable 3 closed more than 6 months prior to the effective date. Please comment on the use of a dated sale and whether a market conditions (time) adjustment is warranted.
3. Comparable 1 is located on the opposite side of State Hwy 121. Please comment on any locational differences.
4. Please provide sales considered but not used and the reason each was excluded.`,
    notes: [
      "Subject: 2,940 sq ft two-story, built 2004, inground pool, backs to greenbelt, 0.31 acre.",
      "Search: 12 months, 1 mile, 2,400 to 3,400 sq ft, two-story. 7 closed sales. 3 used, 4 excluded.",
      "Comp 2: Hawthorne Ridge, same school district and builder, built 2006. Only recent sale with a greenbelt lot. Location commentary on page 9.",
      "Comp 3: closed 9 months before effective date. Market section (page 3): median sale price +0.8% over 12 months, months of supply steady at 2.6. No time adjustment. Comp 3 is the only other two-story with a pool in the search.",
      "Comp 1: across SH 121 but same district and same elementary school. Already discussed on page 9. Two pairs in workfile showed no measurable difference across 121 for this price range.",
      "Excluded: 1123 Brookhollow Dr (REO, sold as-is, roof damage per MLS); 77 Sundance Ln (one-story); 902 Wren Way (new construction, $25,000 builder concessions); 1540 Oak Bend (one-story, 2,410 sq ft).",
    ],
    opening:
      "Thank you for the review. Responses to each item are below. An addendum with the same commentary has been added to the report.",
    rows: [
      {
        n: "1",
        condition:
          "Comparable 2 is located 1.38 miles from the subject. Neighborhood boundaries indicate a 1 mile radius. Please explain why closer sales were not utilized.",
        group: "Answered, p. 9",
        response: (
          <>
            <strong>Comparable 2 distance (1.38 miles).</strong> The search covered all closed sales within 1 mile of
            the subject over the past 12 months with 2,400 to 3,400 sq ft of finished area above grade in two-story
            homes. Seven sales met those criteria. Four were excluded for the reasons listed in item 4. Comparable 2 was
            extended to 1.38 miles because it is the only recent sale with a greenbelt lot, which the subject also has.
            It is in the same school district, by the same builder, and two years newer than the subject. Location
            commentary for Comparable 2 is on page 9.
          </>
        ),
      },
      {
        n: "2",
        condition:
          "Comparable 3 closed more than 6 months prior to the effective date. Please comment on the use of a dated sale and whether a market conditions (time) adjustment is warranted.",
        group: "Answered, p. 3",
        response: (
          <>
            <strong>Comparable 3 sale date (9 months).</strong> Market conditions are analyzed on page 3. Over the 12
            months before the effective date the median sale price changed by +0.8% and months of supply held steady at
            2.6. Based on this data no market conditions adjustment was applied. Comparable 3 was retained because it is
            the only other two-story sale with an inground pool in the search area.
          </>
        ),
      },
      {
        n: "3",
        condition:
          "Comparable 1 is located on the opposite side of State Hwy 121. Please comment on any locational differences.",
        group: "Answered, p. 9",
        response: (
          <>
            <strong>Comparable 1 location (opposite side of SH 121).</strong> Comparable 1 is in the same school
            district and attendance zone as the subject. Paired sales in the workfile did not show a measurable price
            difference between homes on either side of SH 121 in this price range, so no location adjustment was
            applied. This is also discussed on page 9.
          </>
        ),
      },
      {
        n: "4",
        condition: "Please provide sales considered but not used and the reason each was excluded.",
        group: "Needs your input",
        response: (
          <>
            <strong>Sales considered but not used.</strong>
            <table className={s.mini}>
              <thead>
                <tr>
                  <th scope="col">Address</th>
                  <th scope="col">Reason not used</th>
                </tr>
              </thead>
              <tbody>
                <tr>
                  <td>1123 Brookhollow Dr</td>
                  <td>REO sale, sold as-is with roof damage noted in MLS</td>
                </tr>
                <tr>
                  <td>77 Sundance Ln</td>
                  <td>One-story design</td>
                </tr>
                <tr>
                  <td>902 Wren Way</td>
                  <td>New construction with $25,000 in builder concessions</td>
                </tr>
                <tr>
                  <td>1540 Oak Bend</td>
                  <td>One-story design</td>
                </tr>
              </tbody>
            </table>
          </>
        ),
      },
    ],
    closing: (
      <>
        No change to the comparables, adjustments or opinion of value resulted from this request.{" "}
        {flag("[APPRAISER: confirm the last sentence reflects your conclusion before sending.]")}
      </>
    ),
    summary: { items: 4, answered: 3, quickFix: 0, input: 1, appraiserOnly: 0, flags: 1 },
    didNot: [
      "It did not add, remove or reorder comparables.",
      "It did not suggest a time adjustment. It reported the appraiser's own market data and the appraiser's decision.",
      "It did not state or defend the value figure. The closing line is flagged for the appraiser to confirm.",
    ],
  },
  {
    id: "s2",
    label: "Sample 2",
    jump: "2. Adjustment support",
    eyebrow: "Sample 2 · Support for area, pool, garage and condition adjustments",
    title: "Adjustment support",
    meta: {
      request: "Underwriting conditions",
      client: "Sample Home Lending (via AMC portal)",
      subject: "[subject], Sampleton, FL",
      loan: "SAMPLE-2002",
      form: "URAR",
    },
    received: `From: Underwriting conditions, Sample Home Lending (via AMC portal)
Loan: SAMPLE-2002   Subject: [subject], Sampleton, FL 33000

Prior to approval, the appraiser must address:
a) Provide support for the gross living area adjustment of $40 per sq ft.
b) Provide support for the $15,000 pool adjustment.
c) Provide support for the $5,000 adjustment for the 3-car vs 2-car garage.
d) Comparable 3 received a $20,000 condition adjustment (C4 vs C3). Please explain how this was derived.
e) Net adjustments on Comparable 3 are 18%. Please comment.`,
    notes: [
      "Area adjustment: regression on 38 closed sales in the market area (12 months), coefficient about $43 per sq ft; paired sales 2 pairs at $37 and $41. Used $40. Workfile has the data.",
      "Pool: 2 paired sales, $12,000 and $18,000. Depreciated cost of a 15 year old pool roughly $14,000 to $16,000. Used $15,000.",
      "Garage: 2 pairs in the subdivision, both around $5,000.",
      "Comp 3 condition: original 1998 kitchen and baths per MLS photos and agent comments. Subject fully updated 2023. Two pairs of similar homes differing in update level: $18,000 and $24,000. Used $20,000.",
      "Comp 3 net 18%: kept because it is the only sale on the same street; given least weight (15%); reconciliation on page 11 says so.",
    ],
    opening:
      "Thank you. Support for each adjustment is below. The same explanation has been added to the adjustments addendum.",
    rows: [
      {
        n: "a",
        condition: "Provide support for the gross living area adjustment of $40 per sq ft.",
        group: "Needs your input",
        response: (
          <>
            <strong>Area adjustment ($40 per sq ft of finished area above grade).</strong> A regression of 38 closed
            sales in the market area over the prior 12 months indicated about $43 per sq ft. Two paired sales indicated
            $37 and $41 per sq ft. $40 per sq ft was applied as reasonably supported by both methods. The data is
            retained in the workfile.
          </>
        ),
      },
      {
        n: "b",
        condition: "Provide support for the $15,000 pool adjustment.",
        group: "Needs your input",
        response: (
          <>
            <strong>Pool ($15,000).</strong> Two paired sales indicated contributions of $12,000 and $18,000. A
            depreciated cost estimate for a pool of similar age ranged from about $14,000 to $16,000. $15,000 is within
            both indications.
          </>
        ),
      },
      {
        n: "c",
        condition: "Provide support for the $5,000 adjustment for the 3-car vs 2-car garage.",
        group: "Needs your input",
        response: (
          <>
            <strong>Garage, 3-car vs 2-car ($5,000).</strong> Two paired sales within the subject subdivision each
            indicated about $5,000.
          </>
        ),
      },
      {
        n: "d",
        condition:
          "Comparable 3 received a $20,000 condition adjustment (C4 vs C3). Please explain how this was derived.",
        group: "Needs your input",
        response: (
          <>
            <strong>Comparable 3 condition ($20,000, C4 vs C3).</strong> MLS photos and agent remarks show Comparable 3
            had its original 1998 kitchen and baths at the time of sale. The subject&apos;s kitchen and baths were fully
            updated in 2023. Two paired sales of similar homes differing mainly in update level indicated $18,000 and
            $24,000. $20,000 was applied.
          </>
        ),
      },
      {
        n: "e",
        condition: "Net adjustments on Comparable 3 are 18%. Please comment.",
        group: "Answered, p. 11",
        response: (
          <>
            <strong>Comparable 3 net adjustment (18%).</strong> Comparable 3 is the only recent sale on the
            subject&apos;s street and was retained for that reason. Because of its higher adjustments it was given the
            least weight (15%) in reconciliation, as stated on page 11.
          </>
        ),
      },
    ],
    closing: (
      <>
        No adjustment amounts or the opinion of value were changed in response to this request.{" "}
        {flag("[APPRAISER: confirm before sending.]")}
      </>
    ),
    summary: { items: 5, answered: 1, quickFix: 0, input: 4, appraiserOnly: 0, flags: 1 },
    didNot: [
      "It did not propose different adjustment amounts or a different method.",
      "It used only the figures the appraiser supplied. Where the notes gave a range, the draft repeated the range and did not invent precision.",
      "It did not argue that the lender's question was unreasonable.",
    ],
  },
  {
    id: "s3",
    label: "Sample 3",
    jump: "3. Typos and data-field mismatches",
    eyebrow: "Sample 3 · Clerical mismatches, a missed contract amendment, a license date",
    title: "Typos and data-field mismatches",
    meta: {
      request: "Quality control",
      client: "Sample Appraisal Management Co.",
      subject: "[subject], Sampleton, CA",
      loan: "SAMPLE-3003",
      form: "URAR",
    },
    received: `From: Quality Control, Sample Appraisal Management Co.
Loan: SAMPLE-3003   Subject: [subject], Sampleton, CA 95000

The following items require correction:
1. Year built is 1987 in the Subject section but 1978 in the sales grid.
2. Bath count is 2.1 in the Subject section and 2.0 in the sales grid.
3. Contract price is $412,000. The purchase agreement in our file shows $415,000 per amendment dated 09/30. Please reconcile.
4. Zoning classification field is blank.
5. The photo for Comparable 2 shows house number 1407. Comparable 2 is 1417.
6. Appraiser license expiration date shows 2025.`,
    notes: [
      "Year built: 1978 is right (county record and original permit). Fix page 1.",
      "Baths: 2 full + 1 half. Grid was wrong. Now 2.1 in both.",
      "Contract: I never received the 09/30 amendment. Received it today from the AMC. Price $415,000, no other terms changed, no concessions. Analysis added. No change to my opinion of value.",
      "Zoning: R-1 (single family residential), per city zoning map.",
      "Comp 2 photo: wrong MLS photo uploaded. Replaced with the correct front photo of 1417.",
      "License: renewed, now expires 11/2027. Updated.",
    ],
    opening:
      "Thank you for catching these. All six items have been corrected or addressed, and the revised report is attached.",
    rows: [
      {
        n: "1",
        condition: "Year built is 1987 in the Subject section but 1978 in the sales grid.",
        group: "Quick fix",
        response:
          "Corrected to 1978 in the Subject section, matching the sales grid. 1978 is confirmed by county records and the original building permit.",
      },
      {
        n: "2",
        condition: "Bath count is 2.1 in the Subject section and 2.0 in the sales grid.",
        group: "Quick fix",
        response: "The subject has 2 full baths and 1 half bath. The sales grid has been corrected to 2.1.",
      },
      {
        n: "3",
        condition:
          "Contract price is $412,000. The purchase agreement in our file shows $415,000 per amendment dated 09/30. Please reconcile.",
        group: "Needs your input",
        response: (
          <>
            The 09/30 amendment was not in the appraiser&apos;s original assignment package. It has now been received
            and analyzed. The contract section reflects the amended price of $415,000. No other terms changed and no
            concessions were noted. The amendment did not change the opinion of value.{" "}
            {flag("[APPRAISER: confirm item 3 reflects your conclusion before sending.]")}
          </>
        ),
      },
      {
        n: "4",
        condition: "Zoning classification field is blank.",
        group: "Quick fix",
        response: "Completed as R-1 (single-family residential), per the city zoning map.",
      },
      {
        n: "5",
        condition: "The photo for Comparable 2 shows house number 1407. Comparable 2 is 1417.",
        group: "Quick fix",
        response: "The incorrect photo has been replaced with the front photo of 1417.",
      },
      {
        n: "6",
        condition: "Appraiser license expiration date shows 2025.",
        group: "Quick fix",
        response: "Updated to the current expiration date of 11/2027.",
      },
    ],
    summary: { items: 6, answered: 0, quickFix: 5, input: 1, appraiserOnly: 0, flags: 1 },
    didNot: [
      "It did not treat the higher contract price as a reason to revisit the value. It reported the appraiser's own conclusion and flagged it for confirmation.",
      "It did not apologize at length or add filler. Clerical fixes get a short table.",
    ],
  },
  {
    id: "s4",
    label: "Sample 4",
    jump: '4. "Please consider these comps"',
    eyebrow: "Sample 4 · The borrower's agent sent three sales",
    title: '"Please consider these comps"',
    meta: {
      request: "Consider additional sales",
      client: "Sample Home Lending (via AMC portal)",
      subject: "[subject], Sampleton, FL",
      loan: "SAMPLE-4004",
      form: "URAR",
    },
    received: `From: Sample Home Lending, via AMC portal
Loan: SAMPLE-4004   Subject: [subject], Sampleton, FL 34000

The borrower's agent has provided the following sales, which they believe are more comparable to the subject. Please consider these sales and comment. Revise the report if warranted.

A) 5108 Cedar Glen Ct   closed 04/2026
B) 221 Marsh Wren Ln    closed 11/2025
C) 39 Harbor View Dr    pending`,
    notes: [
      "Subject: 1,850 sq ft one-story, built 1996, C3, no pool, interior lot in Heron Point.",
      "A) Cedar Glen: 1,910 sq ft, fully remodeled 2025 (C2) per MLS, pool, lake lot. Superior condition, pool and view. Would need large adjustments in 3 categories. My comps 1 and 2 are both C3, no pool, same subdivision.",
      "B) Marsh Wren: across Gulf Blvd in Palm Isles, golf course lot, HOA with clubhouse and pool. Different market area and amenity package. Sold 11 months before effective date; I have 3 sales in the subject subdivision within 6 months.",
      "C) Harbor View: pending, not closed. I already show 2 pending sales as listings on page 8 for market support. Contract price not available.",
      "Conclusion: considered all three. No change to comps or value.",
      "Note: if the borrower wants to formally challenge the value, that goes through the lender's reconsideration of value process.",
    ],
    opening:
      "Thank you for passing these along. Each sale was considered. Comments are below and have been added to the report as an addendum.",
    rows: [
      {
        n: "A",
        condition: "5108 Cedar Glen Ct, closed 04/2026.",
        group: "Needs your input",
        response: (
          <>
            <strong>5108 Cedar Glen Ct (closed 04/2026).</strong> Considered. MLS records show this home was fully
            remodeled in 2025 and has an inground pool and a lake lot. The subject has none of these features and was
            rated C3. Using this sale would require significant adjustments for condition, pool and view. Comparables 1
            and 2 are in the subject&apos;s subdivision, have similar condition ratings and no pools, and needed smaller
            adjustments, so they were considered more reliable indicators.
          </>
        ),
      },
      {
        n: "B",
        condition: "221 Marsh Wren Ln, closed 11/2025.",
        group: "Needs your input",
        response: (
          <>
            <strong>221 Marsh Wren Ln (closed 11/2025).</strong> Considered. This sale is in Palm Isles, across Gulf
            Blvd, on a golf course lot in an HOA with a clubhouse and community pool. That is a different market area
            and amenity package from the subject&apos;s subdivision. It also closed 11 months before the effective date,
            while three sales within the subject subdivision closed within the prior 6 months.
          </>
        ),
      },
      {
        n: "C",
        condition: "39 Harbor View Dr, pending.",
        group: "Answered, p. 8",
        response: (
          <>
            <strong>39 Harbor View Dr (pending).</strong> This sale has not closed and its contract price is not
            available. Pending sales in the subject&apos;s market are already reported as listings on page 8 for market
            support.
          </>
        ),
      },
    ],
    closing: (
      <>
        After considering these sales, the comparables selected and the opinion of value were not changed. If the
        borrower wishes to formally request a reconsideration of value, that request can be submitted through the
        lender&apos;s reconsideration of value process.{" "}
        {flag("[APPRAISER: confirm your conclusion and whether you want the last paragraph included.]")}
      </>
    ),
    summary: { items: 3, answered: 1, quickFix: 0, input: 2, appraiserOnly: 0, flags: 1 },
    didNot: [
      "It did not treat the agent's sales as a reason to move the value, and it did not argue against the borrower or agent personally.",
      "It took each sale seriously and explained the appraiser's reasoning from the appraiser's notes. Lenders are allowed to ask an appraiser to consider additional comparable sales (Regulation Z, 12 CFR 1026.42(c)(3)(i)), so a reply that considers them and explains the decision is the professional response.",
      "It pointed to the formal reconsideration of value route instead of reopening the analysis informally.",
    ],
  },
  {
    id: "s5",
    label: "Sample 5",
    jump: "5. A UAD 3.6 field question",
    eyebrow: "Sample 5 · Weights vs commentary, levels, area terms, the pool row",
    title: "A UAD 3.6 field question",
    meta: {
      request: "Revision #1",
      client: "Sample Valuation Services (AMC)",
      subject: "[subject], Sampleton, TX",
      loan: "SAMPLE-5005",
      form: "URAR (UAD 3.6)",
    },
    srcJob: (
      <>
        {"The four conditions are modeled on issues in Fannie Mae and Freddie Mac, "}
        <a href="https://sf.freddiemac.com/docs/pdf/uad-lessons-learned-job-aid.pdf">
          UAD 3.6 Job Aid: Guidance for Appraisers through Lessons Learned
        </a>
        {" (version 1.0, June 23, 2026), items 1(a) to 1(b), 3, 7 and 8."}
      </>
    ),
    received: `From: Collateral Review, Sample Valuation Services (AMC)
Loan: SAMPLE-5005   Subject: [subject], Sampleton, TX 78000
Form: URAR (UAD 3.6)

1. Sales Comparison Approach: Comparable Weight is reported as Most for Comp 1 and Less for Comps 2 and 3. The Reconciliation of Sales Comparison Approach commentary states "all comparables were given equal consideration." Please reconcile.
2. Unit Interior: Levels in Unit is 2, but Level and Room Detail lists 3 levels (including Basement). Please correct.
3. Commentary refers to "GLA." Please use UAD 3.6 area terminology consistent with the Area Breakdown.
4. The inground pool was entered in an added "Other" row in the General Information section of the grid. Please report it in Property Amenities as a Water Feature.`,
    notes: [
      'Weights are what I intended: Most on Comp 1, Less on Comps 2 and 3. Comp 1 is closest, most recent and most similar. The "equal consideration" sentence is old canned text from my 2.6 template. Replace it.',
      "Basement counts as a level. Levels in Unit should be 3.",
      'Replace "GLA" with "finished area above grade" everywhere in my commentary.',
      "Pool moved to Property Amenities, Water Feature row. Same $15,000 adjustment, no other change.",
      "No change to the opinion of value.",
    ],
    opening: "Thank you. All four items have been corrected in the revised UAD 3.6 report.",
    rows: [
      {
        n: "1",
        condition:
          'Sales Comparison Approach: Comparable Weight is reported as Most for Comp 1 and Less for Comps 2 and 3. The Reconciliation of Sales Comparison Approach commentary states "all comparables were given equal consideration." Please reconcile.',
        group: "Needs your input",
        response: (
          <>
            <strong>Comparable Weight and reconciliation commentary.</strong> The reported Comparable Weight (Most for
            Comparable 1, Less for Comparables 2 and 3) reflects the appraiser&apos;s analysis. The commentary sentence
            stating equal consideration was carried over in error and has been replaced with:
            <blockquote>
              &quot;Comparable 1 was given the most emphasis as the closest, most recent and most similar sale.
              Comparables 2 and 3 were given less emphasis because they required larger adjustments.&quot;
            </blockquote>
            {flag("[APPRAISER: edit this sentence so it states your actual reasoning.]")}
          </>
        ),
      },
      {
        n: "2",
        condition:
          "Unit Interior: Levels in Unit is 2, but Level and Room Detail lists 3 levels (including Basement). Please correct.",
        group: "Quick fix",
        response: (
          <>
            <strong>Levels in Unit.</strong> Corrected to 3, so it matches the three rows in Level and Room Detail
            (Basement, Level 1, Level 2).
          </>
        ),
      },
      {
        n: "3",
        condition: 'Commentary refers to "GLA." Please use UAD 3.6 area terminology consistent with the Area Breakdown.',
        group: "Quick fix",
        response: (
          <>
            <strong>Area terminology.</strong> References to &quot;GLA&quot; in the commentary have been replaced with
            &quot;finished area above grade,&quot; consistent with the Area Breakdown.
          </>
        ),
      },
      {
        n: "4",
        condition:
          'The inground pool was entered in an added "Other" row in the General Information section of the grid. Please report it in Property Amenities as a Water Feature.',
        group: "Quick fix",
        response: (
          <>
            <strong>Inground pool.</strong> Moved from the added row in General Information to the Property Amenities
            section as a Water Feature. The adjustment amount is unchanged.
          </>
        ),
      },
    ],
    closing: <>These were reporting corrections. The opinion of value did not change.</>,
    summary: { items: 4, answered: 0, quickFix: 3, input: 1, appraiserOnly: 0, flags: 1 },
    didNot: [
      "It did not change the Comparable Weight answers. It rewrote the commentary to match the Most and Less answers the appraiser had already reported, and asked the appraiser to edit the reasoning.",
      "It did not move the pool adjustment amount. It moved only the row.",
    ],
  },
];
