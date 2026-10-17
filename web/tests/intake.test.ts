import { describe, expect, it } from "vitest";
import {
  compose,
  endpointPayload,
  HIT_LABEL,
  isLong,
  mailtoHref,
  scanIdentifiers,
  validate,
  type IntakeValues,
} from "../lib/intake";
import { refCompose, refMailto, refPayload, refScan, refValidate } from "./reference";

const esc = (s: string) => s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
const asRefHtml = (t: string) =>
  scanIdentifiers(t).map((h) => HIT_LABEL[h.kind] + "<code>" + esc(h.match) + "</code>");

const base: IntakeValues = { request: "", notes: "", form: "Not sure", due: "", email: "", redacted: false };

/* Requests an appraiser might paste: addresses, loan and order numbers, samples, edge cases. */
const TEXTS = [
  "",
  "1. Comparable 2 is located 1.38 miles from the subject...",
  "Loan: 123456789   Subject: 4512 Willow Creek Dr, Plano, TX 75024",
  "Loan: SAMPLE-1001   Subject: [subject], Sampleton, TX 75000",
  "Order # AB-99812 for 77 Sundance Ln and 902 Wren Way.",
  "file no. 2026-00418 case number: X1234567 order: 55",
  "1123 Brookhollow Dr; 77 Sundance Ln; 902 Wren Way; 1540 Oak Bend; 12 N Main Street; 5 S. Elm Ave; 8 Long Lake Rd; 9 Old Mill Ct.",
  "Subject at 400 E Market Street. loan #ABC-123456 order number 9988776 file: Q-77881 case 12345678 loan 87654321 order 11223344",
  "<b>3 Oak Ln</b> & loan #ZZ<9999999",
  "A) 5108 Cedar Glen Ct   closed 04/2026\nB) 221 Marsh Wren Ln    closed 11/2025\nC) 39 Harbor View Dr    pending",
  "1234567 Big Street",
  "Loan number SAMPLE-5005 and loan number 5005-SAMPLE",
];

describe("identifier check matches the HTML script", () => {
  for (const t of TEXTS) {
    it(JSON.stringify(t.slice(0, 50)), () => {
      expect(asRefHtml(t)).toEqual(refScan(t));
    });
  }
  it("flags a subject address and a loan number", () => {
    const hits = scanIdentifiers("Loan: 123456789   Subject: 4512 Willow Creek Dr, Plano");
    expect(hits).toEqual([
      { kind: "address", match: "4512 Willow Creek Dr" },
      { kind: "loan", match: "Loan: 123456789" },
    ]);
  });
  it("ignores SAMPLE loan numbers", () => {
    expect(scanIdentifiers("Loan: SAMPLE-1001")).toEqual([]);
  });
  it("is stable across repeated calls (global regex state is reset)", () => {
    const t = TEXTS[7];
    expect(scanIdentifiers(t)).toEqual(scanIdentifiers(t));
  });
});

const CASES: IntakeValues[] = [
  base,
  { ...base, request: "   " , redacted: true },
  { ...base, request: "1. Fix the zoning field.", redacted: false },
  { ...base, request: "1. Fix the zoning field.", redacted: true },
  { ...base, request: "x", email: "not-an-email", redacted: true },
  { ...base, request: "", email: "bad", redacted: false },
  { ...base, request: "  item  ", notes: "  see p9  ", form: "UAD 3.6", due: " Tue 2 pm ", email: " a@b.co ", redacted: true },
  { ...base, request: "r".repeat(1800), redacted: true },
  { ...base, request: "r".repeat(2000), notes: "n".repeat(300), form: "UAD 2.6", redacted: true },
  { ...base, request: "Comp 2 & <3> \"quotes\" 'apostrophes' #hash ?q=1", notes: "100% sure", redacted: true },
];

describe("validation matches the HTML script", () => {
  for (const [i, v] of CASES.entries()) {
    it(`case ${i}`, () => {
      const ref = refValidate(v);
      const got = validate(v);
      expect(got.errors).toEqual(ref.errors);
      expect(got.first).toEqual(ref.first);
      expect(got.first === null).toBe(ref.ok);
    });
  }
  it("blocks an empty request", () => {
    expect(validate({ ...base, redacted: true }).first).toBe("request");
  });
  it("blocks an unticked redaction box", () => {
    expect(validate({ ...base, request: "x" }).first).toBe("redacted");
  });
  it("requires the email only when an endpoint is set", () => {
    expect(validate({ ...base, request: "x", redacted: true }, false).first).toBeNull();
    expect(validate({ ...base, request: "x", redacted: true }, true).first).toBe("email");
  });
});

describe("composed email matches the HTML script", () => {
  for (const [i, v] of CASES.entries()) {
    it(`case ${i}`, () => {
      const body = compose(v);
      expect(body).toBe(refCompose(v));
      const ref = refMailto("drafts@stiphq.com", body);
      expect(mailtoHref("drafts@stiphq.com", body)).toBe(ref.href);
      expect(isLong(body)).toBe(ref.long);
      expect(endpointPayload(v)).toBe(refPayload(v));
    });
  }
  it("swaps in (paste here) past 1,800 characters", () => {
    const body = compose({ ...base, request: "r".repeat(2000), redacted: true });
    expect(isLong(body)).toBe(true);
    expect(decodeURIComponent(mailtoHref("a@b.co", body))).toContain("(paste here)");
  });
});
