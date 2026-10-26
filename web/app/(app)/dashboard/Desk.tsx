"use client";

import Link from "next/link";
import { useCallback, useEffect, useRef, useState, type FormEvent } from "react";
import { Box, Entry, ValueBox } from "@/components/Box";
import { buttonClass } from "@/components/Button";
import { Checks } from "@/components/Checks";
import { Section } from "@/components/Section";
import { loadMe, useMe } from "@/components/app/AppNav";
import { Scroll } from "@/components/app/Scroll";
import ui from "@/components/app/App.module.css";
import { api, errorText, query, type RequestDetail, type RequestSummary } from "@/lib/app-api";

const FORMS = ["UAD 3.6", "UAD 2.6", "Not sure"] as const;

export function Desk() {
  const me = useMe();
  const [requests, setRequests] = useState<RequestSummary[] | null>(null);
  const [listError, setListError] = useState("");

  const refresh = useCallback(() => {
    api<{ requests: RequestSummary[] }>("/requests")
      .then((r) => setRequests(r.requests))
      .catch((e) => setListError(errorText(e)));
  }, []);
  useEffect(refresh, [refresh]);

  const paid = query("paid") === "1";

  return (
    <>
      <Section id="desk" label="Your desk" labelledBy="h-desk" hero>
        <div className={`${ui.cols} ${ui.c2}`}>
          <div>
            <span className="t-label">{me ? me.user.email : "Loading"}</span>
            <h1 className="t-display" id="h-desk">
              Your desk.
            </h1>
            {paid ? (
              <div className={ui.notice} role="status">
                <b>Thank you.</b> Your membership is being set up. It shows here as soon as Stripe confirms it, usually
                within a minute.
              </div>
            ) : null}
            <p className="lede">
              Forward a revision request to your own address, or paste it below. Add a few lines of notes. Every draft is checked line by line against your request and notes before it comes back to you by email.
            </p>
            <Box label="Your forwarding address">
              <Entry k="Forward to">
                <span className={ui.address}>{me?.account.forwarding_address ?? "..."}</span>
              </Entry>
              <Entry k="Notes">Write your notes above the forwarded message.</Entry>
            </Box>
            <Plan />
          </div>
          <div>
            <ValueBox />
            <p className="t-small">
              Before anything reaches the AI model, Stip removes the subject address, loan or file numbers and
              borrower names, and puts them back in the draft you receive. Each request shows what was removed.
            </p>
          </div>
        </div>
      </Section>

      <Section id="paste" label="New request" labelledBy="h-paste">
        <h2 className="t-h2" id="h-paste">
          Paste a revision request.
        </h2>
        <PasteForm onSent={refresh} />
      </Section>

      <Section id="file" label="Requests" labelledBy="h-file">
        <h2 className="t-h2" id="h-file">
          Past requests and replies.
        </h2>
        <p className="t-small measure">
          Request text and drafts are deleted from Stip within 7 days of sending the draft. The row stays, so you can
          see what was sent and when. Our email providers keep copies for a limited time, then delete them: up to 30 days for emails we send you, and up to 45 days for emails you send us. Replies you save go to your <Link href="/library">library</Link>.
        </p>
        {listError ? <div className={ui.notice}>{listError}</div> : null}
        <RequestTable rows={requests} />
      </Section>
    </>
  );
}

function Plan() {
  const me = useMe();
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  if (!me) return null;
  const a = me.account;

  async function go(path: string) {
    setBusy(true);
    setErr("");
    try {
      const r = await api<{ url: string }>(path, { body: {} });
      window.location.href = r.url;
    } catch (e) {
      setErr(errorText(e));
      setBusy(false);
    }
  }

  return (
    <Box label="Membership">
      <Entry k="Plan">
        {a.is_member ? "Founding member, $29 a month" : a.free_draft_available ? "First draft free" : "Free draft used"}
      </Entry>
      {a.is_member && a.paid_through_label ? (
        <Entry k={a.cancel_at_period_end ? "Ends" : "Renews"}>{a.paid_through_label}</Entry>
      ) : null}
      <div className={ui.submitRow}>
        {a.is_member || a.has_billing ? (
          <button type="button" className={buttonClass("secondary")} disabled={busy} onClick={() => go("/billing/portal")}>
            Billing and cancel
          </button>
        ) : (
          <button type="button" className={buttonClass()} disabled={busy} onClick={() => go("/billing/checkout")}>
            Become a founding member
          </button>
        )}
        {err ? <span className="t-small">{err}</span> : null}
      </div>
    </Box>
  );
}

function PasteForm({ onSent }: { onSent: () => void }) {
  const me = useMe();
  const [request, setRequest] = useState("");
  const [notes, setNotes] = useState("");
  const [form, setForm] = useState<(typeof FORMS)[number]>("Not sure");
  const [due, setDue] = useState("");
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState<{ kind: "ok" | "err"; text: string; ref?: string } | null>(null);
  const msgRef = useRef<HTMLDivElement>(null);
  const reqRef = useRef<HTMLTextAreaElement>(null);

  useEffect(() => {
    if (msg) msgRef.current?.focus();
  }, [msg]);

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    if (!request.trim()) {
      setMsg({ kind: "err", text: "Check: paste the revision request first." });
      reqRef.current?.focus();
      return;
    }
    setBusy(true);
    try {
      const r = await api<RequestDetail>("/requests", { body: { request, notes, form, due } });
      const removed = r.removed_summary ? ` Removed before drafting: ${r.removed_summary}.` : "";
      setMsg({
        kind: "ok",
        ref: r.ref,
        text:
          r.status === "Waiting for membership"
            ? `${r.ref} is on hold: your free draft is used. Become a founding member and it goes straight into drafting.${removed}`
            : `${r.ref} is in. Your draft is due back by ${r.due_ct}.${removed}`,
      });
      setRequest("");
      setNotes("");
      setDue("");
      onSent();
      loadMe(true);
    } catch (err) {
      setMsg({ kind: "err", text: errorText(err) });
    } finally {
      setBusy(false);
    }
  }

  return (
    <form onSubmit={onSubmit} noValidate>
      {msg ? (
        <div className={ui.notice} ref={msgRef} tabIndex={-1} role={msg.kind === "err" ? "alert" : "status"}>
          {msg.text}{" "}
          {msg.ref ? <Link href={`/dashboard/request?ref=${msg.ref}`}>Open {msg.ref}</Link> : null}
        </div>
      ) : null}
      <div className={ui.fieldset}>
        <div className={ui.fld}>
          <label htmlFor="request">The revision request, as received (Required)</label>
          <span className={ui.hint} id="request-hint">
            Paste every condition. The subject address, loan or file numbers and borrower names are removed before the
            AI model sees anything. Comparable addresses stay; they are public sales.
          </span>
          <textarea
            id="request"
            ref={reqRef}
            className={ui.textarea}
            rows={10}
            aria-describedby="request-hint"
            value={request}
            onChange={(e) => setRequest(e.target.value)}
          />
        </div>
        <div className={ui.fld}>
          <label htmlFor="notes">Your notes</label>
          <span className={ui.hint} id="notes-hint">
            What you decided, what changed and what didn&apos;t, with page numbers. The draft uses only these facts.
          </span>
          <textarea
            id="notes"
            className={ui.textarea}
            rows={5}
            aria-describedby="notes-hint"
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
          />
        </div>
        <div className={ui.fld}>
          <span className={ui.legend} id="form-legend">
            Form
          </span>
          <div className={ui.radios} role="radiogroup" aria-labelledby="form-legend">
            {FORMS.map((f) => (
              <label key={f}>
                <input type="radio" name="form" value={f} checked={form === f} onChange={() => setForm(f)} />
                {f}
              </label>
            ))}
          </div>
        </div>
        <div className={ui.fld}>
          <label htmlFor="due">Due back to your client</label>
          <span className={ui.hint}>Optional. If it is tighter than our turnaround, say so here.</span>
          <input id="due" className={ui.input} type="text" value={due} onChange={(e) => setDue(e.target.value)} />
        </div>
        <div className={ui.submitRow}>
          <button type="submit" className={buttonClass()} disabled={busy}>
            Send for drafting
          </button>
          <span className="t-small">
            Same business day if it arrives by 2 pm US Central, Monday to Friday. Later ones by noon the next business
            day. {me && !me.account.is_member && !me.account.free_draft_available ? "Your free draft is used." : ""}
          </span>
        </div>
      </div>
      <Checks
        items={[
          { never: true, text: "Stip never reads, suggests or writes an opinion of value." },
          { never: true, text: "Stip never sends anything to your client." },
        ]}
      />
    </form>
  );
}

export function RequestTable({ rows }: { rows: RequestSummary[] | null }) {
  if (rows === null) return <div className={ui.empty}>Loading.</div>;
  if (!rows.length)
    return (
      <div className={ui.tableWrap}>
        <div className={ui.empty}>No requests yet. Forward one to your address or paste it above.</div>
      </div>
    );
  return (
    <Scroll label="Requests">
      <table className={ui.table}>
        <thead>
          <tr>
            <th scope="col">Request</th>
            <th scope="col">Received</th>
            <th scope="col">Status</th>
            <th scope="col">Due or sent</th>
            <th scope="col">Items</th>
            <th scope="col">Flags</th>
            <th scope="col">Text</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.ref}>
              <td>
                <Link href={`/dashboard/request?ref=${r.ref}`} className={ui.typed}>
                  {r.ref}
                </Link>
                {r.is_free ? <div className="t-small">Free draft</div> : null}
              </td>
              <td>{r.received_ct}</td>
              <td>
                <span className={`${ui.tag} ${r.status === "Sent" ? "" : ui.dash}`}>{r.status}</span>
              </td>
              <td>{r.sent_ct ? `Sent ${r.sent_ct}` : `Due ${r.due_ct}`}</td>
              <td>{r.items || ""}</td>
              <td>{r.flags || ""}</td>
              <td>{r.deleted ? `Deleted ${r.deleted_ct}` : r.delete_on ? `Deleted by ${r.delete_on}` : "Kept until sent"}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </Scroll>
  );
}
