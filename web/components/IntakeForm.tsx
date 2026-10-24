"use client";

import { useEffect, useRef, useState, type FormEvent, type ReactNode } from "react";
import { buttonClass } from "./Button";
import { Missing } from "./Missing";
import {
  FORM_TYPES,
  HIT_LABEL,
  MESSAGES,
  compose,
  endpointPayload,
  isLong,
  mailtoHref,
  scanIdentifiers,
  validate,
  type FormType,
  type IdentifierHit,
  type IntakeErrors,
  type IntakeValues,
} from "@/lib/intake";
import styles from "./IntakeForm.module.css";

type Props = {
  /** {{REPLY_EMAIL}}. null = not configured. */
  replyEmail: string | null;
  /** {{INTAKE_ENDPOINT}}. null = use mailto (the default). */
  endpoint: string | null;
};

/* The "after" panel's message: the default sentence carries a mailto link; every
   replacement is plain text, exactly as the HTML's textContent swaps were. */
type AfterMsg = { kind: "default" } | { kind: "text"; text: string };

function ReplyTo({ email }: { email: string | null }): ReactNode {
  return email ? <a href={`mailto:${email}`}>{email}</a> : <Missing env="NEXT_PUBLIC_REPLY_EMAIL" />;
}

export function IntakeForm({ replyEmail, endpoint }: Props) {
  const useEndpoint = endpoint !== null && /^https:\/\//.test(endpoint);
  const to = replyEmail ?? "the reply address (not configured: NEXT_PUBLIC_REPLY_EMAIL)";

  const [request, setRequest] = useState("");
  const [notes, setNotes] = useState("");
  const [form, setForm] = useState<FormType>("Not sure");
  const [due, setDue] = useState("");
  const [email, setEmail] = useState("");
  const [redacted, setRedacted] = useState(false);

  const [hits, setHits] = useState<IdentifierHit[]>([]);
  const [errors, setErrors] = useState<IntakeErrors | null>(null);
  const [afterOpen, setAfterOpen] = useState(false);
  const [afterHeading, setAfterHeading] = useState(MESSAGES.afterHeading);
  const [afterMsg, setAfterMsg] = useState<AfterMsg>({ kind: "default" });
  const [composed, setComposed] = useState("");
  const [copyStatus, setCopyStatus] = useState("");

  const reqRef = useRef<HTMLTextAreaElement>(null);
  const emailRef = useRef<HTMLInputElement>(null);
  const redRef = useRef<HTMLInputElement>(null);
  const afterRef = useRef<HTMLDivElement>(null);
  const composedRef = useRef<HTMLTextAreaElement>(null);
  const focusAfter = useRef(false);

  /* Identifier check (DESIGN.md 5.10): browser only, 400 ms after typing stops. */
  const typed = useRef(false);
  useEffect(() => {
    if (!typed.current) return;
    const t = setTimeout(() => setHits(scanIdentifiers(request)), 400);
    return () => clearTimeout(t);
  }, [request]);

  useEffect(() => {
    if (afterOpen && focusAfter.current) {
      focusAfter.current = false;
      afterRef.current?.focus();
    }
  });

  function onSubmit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const values: IntakeValues = { request, notes, form, due, email, redacted };
    const v = validate(values, useEndpoint);
    setErrors(v.errors);
    if (v.first) {
      ({ request: reqRef, email: emailRef, redacted: redRef })[v.first].current?.focus();
      return;
    }
    const body = compose(values);
    setComposed(body);
    setAfterHeading(MESSAGES.afterHeading);
    setAfterMsg({ kind: "default" });

    if (useEndpoint && endpoint) {
      fetch(endpoint, { method: "POST", headers: { "Content-Type": "application/json" }, body: endpointPayload(values) })
        .then((r) => {
          if (!r.ok) throw new Error(String(r.status));
          setAfterMsg({ kind: "text", text: MESSAGES.received });
          setAfterHeading(MESSAGES.receivedHeading);
        })
        .catch(() => {
          setAfterMsg({ kind: "text", text: MESSAGES.failed(to) });
        });
    } else if (replyEmail) {
      if (isLong(body)) {
        try {
          navigator.clipboard.writeText(body).catch(() => {});
        } catch {}
        setAfterMsg({ kind: "text", text: MESSAGES.long(replyEmail) });
      }
      window.location.href = mailtoHref(replyEmail, body);
    } else {
      /* Not configured: never open a mailto to nowhere. Show the text to copy instead. */
      setAfterMsg({ kind: "text", text: "No email was opened because the reply address is not configured (NEXT_PUBLIC_REPLY_EMAIL)." });
    }
    focusAfter.current = true;
    setAfterOpen(true);
  }

  function onCopy() {
    const ta = composedRef.current;
    ta?.select();
    const done = () => setCopyStatus(MESSAGES.copied(to));
    const legacy = () => {
      try {
        document.execCommand("copy");
        done();
      } catch {
        setCopyStatus(MESSAGES.copyFallback);
      }
    };
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(composed).then(done, legacy);
    } else {
      legacy();
    }
  }

  const inv = (k: keyof IntakeErrors) => (errors ? String(errors[k]) as "true" | "false" : undefined);

  return (
    <form id="intake" className={styles.form} noValidate onSubmit={onSubmit}>
      <fieldset className={styles.fieldset}>
        <legend className="vh">Your revision request</legend>
        <div className={styles.fld}>
          <label htmlFor="f-request">
            Revision request, as received <span className={styles.req}>(required)</span>
          </label>
          <span className={styles.hint} id="h-request">
            Paste the conditions from the portal or the email. Replace the borrower name, subject address and loan
            number with [borrower], [subject] and [loan].
          </span>
          <textarea
            ref={reqRef}
            id="f-request"
            name="request"
            rows={10}
            required
            aria-describedby="h-request e-request id-check"
            aria-invalid={inv("request")}
            placeholder="1. Comparable 2 is located 1.38 miles from the subject..."
            value={request}
            onChange={(e) => {
              typed.current = true;
              setRequest(e.target.value);
            }}
          ></textarea>
          <span className={styles.err} id="e-request" hidden={!errors?.request}>
            Check: paste the revision request so there&apos;s something to draft.
          </span>
          <div className={styles.notice} id="id-check" hidden={hits.length === 0} aria-live="polite">
            {hits.length > 0 ? (
              <>
                <strong>Before you send, check these.</strong>
                <ul>
                  {hits.map((h, i) => (
                    <li key={i}>
                      {HIT_LABEL[h.kind]}
                      <code>{h.match}</code>
                    </li>
                  ))}
                </ul>
                If this is the subject property or the loan, replace it with [subject] or [loan]. Comparable addresses
                are fine to leave in.
              </>
            ) : null}
          </div>
        </div>
        <div className={styles.fld}>
          <label htmlFor="f-notes">Your notes</label>
          <span className={styles.hint} id="h-notes">
            A few plain lines per item, in your own words. For example: &quot;comp 2 is the only greenbelt sale, see
            p9. No change.&quot;
          </span>
          <textarea
            id="f-notes"
            name="notes"
            rows={5}
            aria-describedby="h-notes"
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
          ></textarea>
        </div>
        <div className={styles.fld} role="radiogroup" aria-labelledby="l-form">
          <span className={styles.legend} id="l-form">
            Form
          </span>
          <div className={styles.radios}>
            {FORM_TYPES.map((t) => (
              <label key={t}>
                <input type="radio" name="form" value={t} checked={form === t} onChange={() => setForm(t)} /> {t}
              </label>
            ))}
          </div>
        </div>
        <div className={styles.fld}>
          <label htmlFor="f-due">Due back to the client</label>
          <span className={styles.hint} id="h-due">
            Optional. For example &quot;Tue 2 pm Pacific&quot;.
          </span>
          <input
            type="text"
            id="f-due"
            name="due"
            autoComplete="off"
            aria-describedby="h-due"
            value={due}
            onChange={(e) => setDue(e.target.value)}
          />
        </div>
        <div className={styles.fld}>
          <label htmlFor="f-email">
            Send the draft to{useEndpoint ? <> <span className={styles.req}>(required)</span></> : null}
          </label>
          <span className={styles.hint} id="h-email">
            {useEndpoint
              ? "Required. The draft comes back to this address."
              : "Optional. Leave blank and we reply to the address you send from."}
          </span>
          <input
            ref={emailRef}
            type="email"
            id="f-email"
            name="email"
            autoComplete="email"
            inputMode="email"
            required={useEndpoint}
            aria-describedby="h-email e-email"
            aria-invalid={inv("email")}
            value={email}
            onChange={(e) => setEmail(e.target.value)}
          />
          <span className={styles.err} id="e-email" hidden={!errors?.email}>
            {useEndpoint && !email.trim()
              ? "Check: add the address the draft should go to."
              : "Check: that doesn't look like an email address."}
          </span>
        </div>
        <div className={styles.fld}>
          <label className={styles.tick} htmlFor="f-redacted">
            <input
              ref={redRef}
              type="checkbox"
              id="f-redacted"
              name="redacted"
              required
              aria-describedby="e-redacted"
              aria-invalid={inv("redacted")}
              checked={redacted}
              onChange={(e) => setRedacted(e.target.checked)}
            />{" "}
            <span>
              I&apos;ve removed the borrower name, the subject address and the loan number.{" "}
              <span className={styles.req}>(required)</span>
            </span>
          </label>
          <span className={styles.err} id="e-redacted" hidden={!errors?.redacted}>
            Check: please remove those three identifiers, then tick this box.
          </span>
        </div>
        <div className={styles.submitRow}>
          <button className={buttonClass()} type="submit">
            {useEndpoint ? "Send my request" : "Open it in my email"}
          </button>
          {useEndpoint ? (
            <p className="t-small" id="send-how">
              Pressing the button sends your request to Stip over an encrypted connection. Questions:{" "}
              <ReplyTo email={replyEmail} />.
            </p>
          ) : (
            <p className="t-small" id="send-how">
              Nothing is uploaded from this page. Pressing the button opens an email to <ReplyTo email={replyEmail} />
              {" in your own mail app, filled in, so you can check it before you send it."}
            </p>
          )}
        </div>
      </fieldset>
      <div className={styles.after} id="after" hidden={!afterOpen} tabIndex={-1} ref={afterRef}>
        <h3 className="t-h3">{afterHeading}</h3>
        <p id="after-msg">
          {afterMsg.kind === "default" ? (
            <>
              Check it and press send in your mail app. If nothing opened, copy the text below and email it to{" "}
              <ReplyTo email={replyEmail} />.
            </>
          ) : (
            afterMsg.text
          )}
        </p>
        <label className="vh" htmlFor="f-composed">
          Your request, ready to copy
        </label>
        <textarea id="f-composed" readOnly rows={8} ref={composedRef} value={composed}></textarea>
        <div className="ctas">
          <button className={buttonClass("secondary")} type="button" id="copy" onClick={onCopy}>
            Copy the text
          </button>
        </div>
        <p className="t-small" id="copy-status" aria-live="polite">
          {copyStatus}
        </p>
      </div>
    </form>
  );
}
