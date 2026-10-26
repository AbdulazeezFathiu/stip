"use client";

import Link from "next/link";
import { useCallback, useEffect, useState, type FormEvent } from "react";
import { buttonClass } from "@/components/Button";
import { Section } from "@/components/Section";
import { RequestTable } from "../dashboard/Desk";
import { Scroll } from "@/components/app/Scroll";
import ui from "@/components/app/App.module.css";
import { api, errorText, type LibraryReply, type RequestSummary } from "@/lib/app-api";

export function LibraryView() {
  const [replies, setReplies] = useState<LibraryReply[] | null>(null);
  const [requests, setRequests] = useState<RequestSummary[] | null>(null);
  const [msg, setMsg] = useState("");
  const [title, setTitle] = useState("");
  const [body, setBody] = useState("");
  const [busy, setBusy] = useState(false);

  const load = useCallback(() => {
    api<{ replies: LibraryReply[] }>("/library").then((r) => setReplies(r.replies), (e) => setMsg(errorText(e)));
    api<{ requests: RequestSummary[] }>("/requests").then((r) => setRequests(r.requests), () => setRequests([]));
  }, []);
  useEffect(load, [load]);

  async function add(e: FormEvent) {
    e.preventDefault();
    if (!body.trim()) return setMsg("Check: paste the reply text first.");
    setBusy(true);
    try {
      const r = await api<LibraryReply>("/library", { body: { title, body } });
      setMsg(r.removed_summary ? `Saved. Removed before saving: ${r.removed_summary}.` : "Saved.");
      setTitle("");
      setBody("");
      load();
    } catch (err) {
      setMsg(errorText(err));
    } finally {
      setBusy(false);
    }
  }

  async function remove(id: number) {
    if (!window.confirm("Delete this reply from your library?")) return;
    try {
      await api(`/library/${id}`, { method: "DELETE" });
      load();
    } catch (e) {
      setMsg(errorText(e));
    }
  }

  return (
    <>
      <Section id="library" label="Library" labelledBy="h-library" hero>
        <h1 className="t-display" id="h-library">
          Your reply library.
        </h1>
        <p className="lede">
          Replies you keep here are used, a few at a time, so new drafts sound like you. Only the reply text is kept,
          with the subject address, loan numbers and borrower names removed. Delete any of them at any time.
        </p>
        {msg ? (
          <div className={ui.notice} role="status">
            {msg}
          </div>
        ) : null}
        {replies === null ? (
          <div className={ui.empty}>Loading.</div>
        ) : replies.length ? (
          <Scroll label="Saved replies">
            <table className={ui.table}>
              <thead>
                <tr>
                  <th scope="col">Reply</th>
                  <th scope="col">Saved</th>
                  <th scope="col">From</th>
                  <th scope="col">
                    <span className="vh">Delete</span>
                  </th>
                </tr>
              </thead>
              <tbody>
                {replies.map((r) => (
                  <tr key={r.id}>
                    <td>
                      <details>
                        <summary>{r.title}</summary>
                        <div className={ui.pre}>{r.body}</div>
                      </details>
                    </td>
                    <td>{r.created_ct}</td>
                    <td className={ui.typed}>
                      {r.source_ref ? <Link href={`/dashboard/request?ref=${r.source_ref}`}>{r.source_ref}</Link> : "Pasted"}
                    </td>
                    <td>
                      <button type="button" className={buttonClass("secondary", "sm")} onClick={() => remove(r.id)}>
                        Delete
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </Scroll>
        ) : (
          <div className={ui.tableWrap}>
            <div className={ui.empty}>
              Nothing saved yet. Open a sent request and choose &quot;Save reply to library&quot;, or paste a past reply
              below.
            </div>
          </div>
        )}
      </Section>

      <Section id="add" label="Add a reply" labelledBy="h-add">
        <h2 className="t-h2" id="h-add">
          Paste a reply you wrote before.
        </h2>
        <form onSubmit={add} noValidate>
          <div className={ui.fieldset}>
            <div className={ui.fld}>
              <label htmlFor="lib-title">Title</label>
              <input id="lib-title" className={ui.input} type="text" value={title} onChange={(e) => setTitle(e.target.value)} />
            </div>
            <div className={ui.fld}>
              <label htmlFor="lib-body">Reply text (Required)</label>
              <span className={ui.hint}>Identifiers are removed when you save. Nothing else from the assignment is kept.</span>
              <textarea id="lib-body" className={ui.textarea} rows={8} value={body} onChange={(e) => setBody(e.target.value)} />
            </div>
            <div className={ui.submitRow}>
              <button type="submit" className={buttonClass()} disabled={busy}>
                Save to library
              </button>
            </div>
          </div>
        </form>
      </Section>

      <Section id="history" label="Past requests" labelledBy="h-history">
        <h2 className="t-h2" id="h-history">
          Past requests.
        </h2>
        <p className="t-small measure">
          Every request you have sent. Its text and draft are deleted from Stip within 7 days of sending the draft; the
          record of it stays. Our email providers keep copies for a limited time, then delete them: up to 30 days for emails we send you, and up to 45 days for emails you send us.
        </p>
        <RequestTable rows={requests} />
      </Section>
    </>
  );
}
