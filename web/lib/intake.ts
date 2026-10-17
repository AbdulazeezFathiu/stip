/**
 * Free-draft intake logic, ported line for line from the inline script in
 * site/index.html. Everything here runs in the browser only and makes no network
 * request (the optional endpoint POST lives in the form component).
 */

export type FormType = "UAD 3.6" | "UAD 2.6" | "Not sure";
export const FORM_TYPES: readonly FormType[] = ["UAD 3.6", "UAD 2.6", "Not sure"];

export type IntakeValues = {
  request: string;
  notes: string;
  form: FormType;
  due: string;
  email: string;
  redacted: boolean;
};

/* Identifier check (DESIGN.md 5.10): a notice, never a block. Same patterns as the HTML. */
const ADDR =
  /\b\d{1,6}\s+(?:[NSEW]\.?\s+)?(?:[A-Z][a-z]+\s+){1,3}(?:St|Street|Ave|Avenue|Rd|Road|Dr|Drive|Ln|Lane|Ct|Court|Blvd|Boulevard|Way|Trl|Trail|Pl|Place|Cir|Circle|Pkwy|Parkway|Hwy|Highway|Ter|Terrace|Loop)\b\.?/g;
const LOAN = /\b(?:loan|order|file|case)\s*(?:#|no\.?|number)?\s*:?\s*([A-Z0-9][A-Z0-9-]{5,})/gi;

export type IdentifierHit = { kind: "address" | "loan"; match: string };

export function scanIdentifiers(t: string): IdentifierHit[] {
  const hits: IdentifierHit[] = [];
  let m: RegExpExecArray | null;
  ADDR.lastIndex = 0;
  while ((m = ADDR.exec(t)) && hits.length < 6) {
    hits.push({ kind: "address", match: m[0] });
  }
  LOAN.lastIndex = 0;
  while ((m = LOAN.exec(t)) && hits.length < 8) {
    if (!/SAMPLE/i.test(m[1])) hits.push({ kind: "loan", match: m[0] });
  }
  return hits;
}

export const HIT_LABEL: Record<IdentifierHit["kind"], string> = {
  address: "Possible address: ",
  loan: "Possible loan or file number: ",
};

const EMAIL = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

export type IntakeErrors = { request: boolean; email: boolean; redacted: boolean };
export type IntakeField = keyof IntakeErrors;

/**
 * Same checks, same order as the HTML: an empty request and an unticked redaction
 * box block the send; a malformed optional email blocks it too. `emailRequired`
 * is only true when INTAKE_ENDPOINT is set (DEPLOY.md section 2, step 3).
 */
export function validate(v: IntakeValues, emailRequired = false): { errors: IntakeErrors; first: IntakeField | null } {
  const noReq = !v.request.trim();
  const mail = v.email.trim();
  const badMail = mail ? !EMAIL.test(mail) : emailRequired;
  const noRed = !v.redacted;
  const errors = { request: noReq, email: badMail, redacted: noRed };
  const first: IntakeField | null = noReq ? "request" : badMail ? "email" : noRed ? "redacted" : null;
  return { errors, first };
}

export function compose(v: IntakeValues): string {
  const lines = ["Free draft request", "", "Form: " + (v.form || "Not sure")];
  if (v.due.trim()) lines.push("Due back to client: " + v.due.trim());
  if (v.email.trim()) lines.push("Send the draft to: " + v.email.trim());
  lines.push(
    "Identifiers removed: yes",
    "",
    "REVISION REQUEST, AS RECEIVED",
    "",
    v.request.trim(),
    "",
    "MY NOTES",
    "",
    v.notes.trim() || "(none)",
  );
  return lines.join("\n");
}

/** Some mail clients cut long mailto bodies; past this the text goes to the clipboard. */
export const MAILTO_LIMIT = 1800;
export const MAIL_SUBJECT = "Free draft request";

export function isLong(body: string): boolean {
  return body.length > MAILTO_LIMIT;
}

export function mailtoHref(to: string, body: string): string {
  const mailBody = isLong(body) ? "My revision request and notes are pasted below.\n\n(paste here)" : body;
  return "mailto:" + to + "?subject=" + encodeURIComponent(MAIL_SUBJECT) + "&body=" + encodeURIComponent(mailBody);
}

/** The JSON the endpoint receives: `form, due, email, request, notes, redacted`. */
export function endpointPayload(v: IntakeValues): string {
  return JSON.stringify({
    form: v.form,
    due: v.due,
    email: v.email,
    request: v.request,
    notes: v.notes,
    redacted: true,
  });
}

export const MESSAGES = {
  afterHeading: "Your email should be open now",
  receivedHeading: "Request received",
  received: "Got it. Your draft will come back by email the same business day if it arrived by 2 pm US Central.",
  failed: (to: string) => "That didn’t go through. Copy the text below and email it to " + to + ".",
  long: (to: string) =>
    "Your request is long, so we copied it for you. Paste it into the email that just opened. If nothing opened, copy the text below and email it to " +
    to +
    ".",
  copied: (to: string) => "Copied. Paste it into an email to " + to + ".",
  copyFallback: "Select the text and copy it.",
};
