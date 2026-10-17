"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { buttonClass } from "@/components/Button";
import { Section } from "@/components/Section";
import { DraftGrid } from "@/components/app/DraftGrid";
import { Scroll } from "@/components/app/Scroll";
import ui from "@/components/app/App.module.css";
import { api, draftAsText, errorText, type RequestDetail } from "@/lib/app-api";
import { useQueryParam } from "@/lib/use-query";

const KIND: Record<string, string> = { subject: "Subject address", loan: "Loan or file number", borrower: "Borrower name" };

export function RequestView() {
  const ref = useQueryParam("ref");
  const [r, setR] = useState<RequestDetail | null>(null);
  const [loadErr, setErr] = useState("");
  const [msg, setMsg] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (!ref) return;
    api<RequestDetail>(`/requests/${encodeURIComponent(ref)}`)
      .then(setR)
      .catch((e) => setErr(errorText(e)));
  }, [ref]);
  const err = loadErr;

  async function save() {
    setBusy(true);
    try {
      await api(`/requests/${ref}/library`, { body: { title: "" } });
      setMsg("Saved to your library. Only the reply text is kept, with identifiers removed.");
      setR((x) => (x ? { ...x, saved_to_library: true } : x));
    } catch (e) {
      setMsg(errorText(e));
    } finally {
      setBusy(false);
    }
  }

  async function del() {
    if (!window.confirm(`Delete the text of ${ref} now? This can't be undone.`)) return;
    setBusy(true);
    try {
      await api(`/requests/${ref}`, { method: "DELETE" });
      const fresh = await api<RequestDetail>(`/requests/${ref}`);
      setR(fresh);
      setMsg("Deleted.");
    } catch (e) {
      setMsg(errorText(e));
    } finally {
      setBusy(false);
    }
  }

  async function copy() {
    if (!r?.draft) return;
    try {
      await navigator.clipboard.writeText(draftAsText(r.draft));
      setMsg("Copied. Paste it into your addendum, then fill or delete each flag.");
    } catch {
      setMsg("Select the text in the email and copy it.");
    }
  }

  return (
    <>
      <Section id="request" label="Request" labelledBy="h-request" hero>
        <span className="t-label">
          <Link href="/dashboard">Your desk</Link>
        </span>
        <h1 className="t-display" id="h-request">
          {ref || "Request"}
        </h1>
        {err ? <div className={ui.notice}>{err}</div> : null}
        {msg ? (
          <div className={ui.notice} role="status">
            {msg}
          </div>
        ) : null}
        {r ? (
          <>
            <div className={`${ui.strip} ${ui.s4}`}>
              <div>
                <span className="t-label">Status</span>
                <b>{r.status}</b>
              </div>
              <div>
                <span className="t-label">Received</span>
                <b>{r.received_ct}</b>
              </div>
              <div>
                <span className="t-label">{r.sent_ct ? "Sent" : "Due back"}</span>
                <b>{r.sent_ct || r.due_ct}</b>
              </div>
              <div>
                <span className="t-label">Text</span>
                <b>{r.deleted ? `Deleted ${r.deleted_ct}` : r.delete_on ? `Deleted by ${r.delete_on}` : "Kept until sent"}</b>
              </div>
            </div>
            <div className="ctas">
              {r.draft ? (
                <button type="button" className={buttonClass()} onClick={copy}>
                  Copy the reply
                </button>
              ) : null}
              {r.draft && !r.saved_to_library ? (
                <button type="button" className={buttonClass("secondary")} onClick={save} disabled={busy}>
                  Save reply to library
                </button>
              ) : null}
              {!r.deleted ? (
                <button type="button" className={buttonClass("secondary")} onClick={del} disabled={busy}>
                  Delete now
                </button>
              ) : null}
            </div>
          </>
        ) : null}
      </Section>

      {r && !r.deleted ? (
        <Section id="removed" label="Removed" labelledBy="h-removed">
          <h2 className="t-h2" id="h-removed">
            What was removed before drafting.
          </h2>
          <p className="t-small measure">
            The AI model saw the token, never the original. The originals are put back in the draft emailed to you,
            and deleted with the request.
          </p>
          {r.removed.length ? (
            <Scroll label="Removed before drafting">
              <table className={ui.table}>
                <thead>
                  <tr>
                    <th scope="col">Kind</th>
                    <th scope="col">Replaced with</th>
                    <th scope="col">Original</th>
                  </tr>
                </thead>
                <tbody>
                  {r.removed.map((m) => (
                    <tr key={m.token}>
                      <td>{KIND[m.kind] ?? m.kind}</td>
                      <td className={ui.typed}>{m.token}</td>
                      <td className={ui.typed}>{m.original}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </Scroll>
          ) : (
            <div className={ui.notice}>Nothing needed removing. No subject address, loan number or borrower name was found.</div>
          )}
        </Section>
      ) : null}

      {r?.draft ? (
        <Section id="reply" label="Reply" labelledBy="h-reply" flush>
          <div className={ui.flushHead}>
            <h2 className="t-h2" id="h-reply">
              Your drafted reply.
            </h2>
            <p className="t-small measure">Read every line, fill or delete each flag, then sign and send it yourself.</p>
          </div>
          <DraftGrid draft={r.draft} />
        </Section>
      ) : null}

      {r && !r.deleted && (r.request || r.notes) ? (
        <Section id="sent-in" label="As sent in" labelledBy="h-sentin">
          <h2 className="t-h2" id="h-sentin">
            The request and your notes.
          </h2>
          <span className="t-label">Request</span>
          <div className={ui.pre}>{r.request}</div>
          <span className="t-label">Notes</span>
          <div className={ui.pre}>{r.notes || "(none)"}</div>
        </Section>
      ) : null}

      {r?.deleted ? (
        <Section id="deleted" label="Deleted" labelledBy="h-deleted">
          <h2 className="t-h2" id="h-deleted">
            The text is gone.
          </h2>
          <p className="measure">
            The request, your notes, the draft and what was removed were deleted on {r.deleted_ct}. Only this record
            remains.
            {r.saved_to_library ? " The reply you saved is in your library." : ""}
          </p>
        </Section>
      ) : null}
    </>
  );
}
