"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import { buttonClass } from "@/components/Button";
import { Section } from "@/components/Section";
import { DraftGrid } from "@/components/app/DraftGrid";
import { Scroll } from "@/components/app/Scroll";
import ui from "@/components/app/App.module.css";
import { api, errorText, type AdminDetail, type Draft, type Group } from "@/lib/app-api";
import { useQueryParam } from "@/lib/use-query";
import { DueTag, StatusTag } from "../QueueView";

const GROUPS: { v: Group; label: string }[] = [
  { v: "answered", label: "Answered" },
  { v: "quick_fix", label: "Quick fix" },
  { v: "needs_input", label: "Needs your input" },
  { v: "independence", label: "Appraiser only" },
];
const RULE: Record<string, string> = {
  value_change: "Talks about changing, suggesting or supporting the value",
  value_figure: "A figure next to a value term",
  unsupported_no_change: "States a no-change decision the notes don't record and no [APPRAISER: confirm] flag follows",
};

export function ReviewView() {
  const ref = useQueryParam("ref");
  const [d, setD] = useState<AdminDetail | null>(null);
  const [draft, setDraft] = useState<Draft | null>(null);
  const [dirty, setDirty] = useState(false);
  const [msg, setMsg] = useState("");
  const [busy, setBusy] = useState(false);
  const [closeMsg, setCloseMsg] = useState("");

  function apply(x: AdminDetail) {
    setD(x);
    setDraft(x.draft ? structuredClone(x.draft) : null);
    setDirty(false);
  }

  useEffect(() => {
    if (ref) api<AdminDetail>(`/admin/requests/${encodeURIComponent(ref)}`).then(apply, (e) => setMsg(errorText(e)));
  }, [ref]);

  const open = d ? ["review", "blocked"].includes(d.internal_status) : false;
  const blocked = d?.internal_status === "blocked";

  function edit(fn: (x: Draft) => void) {
    setDraft((cur) => {
      if (!cur) return cur;
      const next = structuredClone(cur);
      fn(next);
      return next;
    });
    setDirty(true);
  }

  async function act(label: string, path: string, body: unknown, method = "POST") {
    setBusy(true);
    setMsg("");
    try {
      const x = await api<AdminDetail>(path, { method, body });
      apply(x);
      setMsg(label);
    } catch (e) {
      setMsg(errorText(e));
    } finally {
      setBusy(false);
    }
  }

  const save = () => act("Saved. The value check ran again.", `/admin/requests/${ref}/draft`, { draft }, "PUT");
  const approve = () => act("Approved. The draft was emailed with the identifiers restored.", `/admin/requests/${ref}/approve`, {});
  const retry = () => act("Drafted again.", `/admin/requests/${ref}/retry`, {});
  const reject = () => {
    if (!window.confirm(`Close ${ref} without a draft?${closeMsg.trim() ? " Your note will be emailed." : ""}`)) return;
    act("Closed.", `/admin/requests/${ref}/reject`, { message: closeMsg });
  };

  const preview = useMemo(() => {
    if (!draft || !d) return null;
    const restore = (t: string) =>
      d.removed.reduce((acc, m) => acc.split(m.token).join(m.original), t);
    return {
      opening: restore(draft.opening),
      closing: restore(draft.closing),
      items: draft.items.map((it) => ({ ...it, title: restore(it.title), condition: restore(it.condition), response: restore(it.response) })),
    };
  }, [draft, d]);

  return (
    <>
      <Section id="review" label="Review" labelledBy="h-review" hero>
        <span className="t-label">
          <Link href="/admin">Review queue</Link>
        </span>
        <h1 className="t-display" id="h-review">
          {ref || "Review"}
        </h1>
        {msg ? (
          <div className={ui.notice} role="status">
            {msg}
          </div>
        ) : null}
        {d ? (
          <>
            <div className={`${ui.strip} ${ui.s4}`}>
              <div>
                <span className="t-label">Status</span>
                <StatusTag status={d.internal_status} />
              </div>
              <div>
                <span className="t-label">Due</span>
                <DueTag item={d} />
              </div>
              <div>
                <span className="t-label">In queue for</span>
                <b>{d.due.age_label}</b>
              </div>
              <div>
                <span className="t-label">Deliver to</span>
                <b>{d.deliver_to}</b>
              </div>
              <div>
                <span className="t-label">Form · source</span>
                <b>
                  {d.form} · {d.source}
                </b>
              </div>
              <div>
                <span className="t-label">Client due</span>
                <b>{d.client_due || "not given"}</b>
              </div>
              <div>
                <span className="t-label">Plan</span>
                <b>{d.is_free ? "Free draft (upsell block included)" : "Member"}</b>
              </div>
              <div>
                <span className="t-label">Attempts · prompt</span>
                <b>
                  {d.attempts} · {d.prompt_version ?? "none"}
                  {d.error_kind ? ` · last error ${d.error_kind}` : ""}
                </b>
              </div>
            </div>

            {blocked ? (
              <div className={ui.hzBanner} role="alert">
                <div>
                  <strong>Blocked by the value check</strong>
                  This draft talks about the value. It cannot be approved until it is edited and the check passes. The
                  appraiser&apos;s own decision can be reported only as a plain no-change line backed by their notes, or
                  replaced with [APPRAISER: confirm your conclusion].
                  <ul>
                    {(d.guard?.findings ?? []).map((f, i) => (
                      <li key={i}>
                        <b>{f.where}</b>: {RULE[f.rule] ?? f.rule}. <span className={ui.typed}>&quot;{f.excerpt}&quot;</span>
                      </li>
                    ))}
                  </ul>
                </div>
              </div>
            ) : d.guard ? (
              <div className={ui.notice}>
                <b>Value check passed.</b>{" "}
                {d.guard.allowed.length
                  ? `${d.guard.allowed.length} no-change line(s) allowed, backed by ${d.guard.allowed.map((a) => (a.basis === "notes" ? "the notes" : "a confirm flag")).join(" and ")}.`
                  : "No value language."}
              </div>
            ) : null}
            {d.warnings.length ? (
              <div className={ui.notice}>
                <b>Warnings:</b> {d.warnings.join(", ")}
              </div>
            ) : null}
            {d.feedback ? (
              <div className={ui.notice}>
                <b>Appraiser&apos;s reply:</b> {d.feedback}
              </div>
            ) : null}

            <div className="ctas">
              {open ? (
                <button
                  type="button"
                  className={buttonClass()}
                  disabled={busy || dirty || blocked}
                  onClick={approve}
                  title={blocked ? "Blocked by the value check" : dirty ? "Save your edits first" : undefined}
                >
                  Approve and send
                </button>
              ) : null}
              {open ? (
                <button type="button" className={buttonClass("secondary")} disabled={busy || !dirty} onClick={save}>
                  Save edits and re-check
                </button>
              ) : null}
              {d && ["failed", "queued", "review", "blocked"].includes(d.internal_status) ? (
                <button type="button" className={buttonClass("secondary")} disabled={busy} onClick={retry}>
                  Draft again
                </button>
              ) : null}
            </div>
          </>
        ) : null}
      </Section>

      {d && draft && open ? (
        <Section id="edit" label="Edit" labelledBy="h-edit">
          <h2 className="t-h2" id="h-edit">
            Read every line. Edit here.
          </h2>
          <p className="t-small measure">
            The text shows tokens ([subject], [loan], [borrower]) as the model saw it. They are restored when the email
            is sent; see the preview below.
          </p>
          <div className={ui.fieldset}>
            <div className={ui.fld}>
              <label htmlFor="opening">Opening line</label>
              <textarea id="opening" className={`${ui.textarea} ${ui.short}`} rows={2} value={draft.opening}
                onChange={(e) => edit((x) => void (x.opening = e.target.value))} />
            </div>
          </div>
          {draft.items.map((it, i) => (
            <div className={ui.itemEd} key={i}>
              <div className={ui.itemEdHead}>
                <div>
                  <label className="t-label" htmlFor={`no-${i}`}>No</label>
                  <input id={`no-${i}`} className={ui.input} value={it.no} onChange={(e) => edit((x) => void (x.items[i].no = e.target.value))} />
                </div>
                <div>
                  <label className="t-label" htmlFor={`title-${i}`}>Title</label>
                  <input id={`title-${i}`} className={ui.input} value={it.title} onChange={(e) => edit((x) => void (x.items[i].title = e.target.value))} />
                </div>
                <div>
                  <label className="t-label" htmlFor={`group-${i}`}>Group</label>
                  <select id={`group-${i}`} className={ui.select} value={it.group}
                    onChange={(e) => edit((x) => void (x.items[i].group = e.target.value as Group))}>
                    {GROUPS.map((g) => (
                      <option key={g.v} value={g.v}>{g.label}</option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="t-label" htmlFor={`page-${i}`}>Page</label>
                  <input id={`page-${i}`} className={ui.input} value={it.page} onChange={(e) => edit((x) => void (x.items[i].page = e.target.value))} />
                </div>
              </div>
              <div className={ui.cond}>{it.condition || "(condition not given)"}</div>
              <div className={ui.resp}>
                <label className="t-label" htmlFor={`resp-${i}`}>Drafted response</label>
                <textarea id={`resp-${i}`} className={ui.textarea} rows={6} value={it.response}
                  onChange={(e) => edit((x) => void (x.items[i].response = e.target.value))} />
              </div>
            </div>
          ))}
          <div className={ui.fieldset}>
            <div className={ui.fld}>
              <label htmlFor="closing">Closing line</label>
              <textarea id="closing" className={`${ui.textarea} ${ui.short}`} rows={2} value={draft.closing}
                onChange={(e) => edit((x) => void (x.closing = e.target.value))} />
            </div>
            <div className={ui.submitRow}>
              <button type="button" className={buttonClass()} disabled={busy || !dirty} onClick={save}>
                Save edits and re-check
              </button>
            </div>
          </div>
        </Section>
      ) : null}

      {preview ? (
        <Section id="preview" label="Preview" labelledBy="h-preview" flush>
          <div className={ui.flushHead}>
            <h2 className="t-h2" id="h-preview">
              What the appraiser receives.
            </h2>
            <p className="t-small">Identifiers restored{dirty ? ", including unsaved edits" : ""}.</p>
          </div>
          <DraftGrid draft={preview} />
        </Section>
      ) : null}

      {d ? (
        <Section id="source" label="Source" labelledBy="h-source">
          <h2 className="t-h2" id="h-source">
            What the model saw.
          </h2>
          <Scroll label="Removed before drafting">
            <table className={ui.table}>
              <thead>
                <tr>
                  <th scope="col">Token</th>
                  <th scope="col">Kind</th>
                  <th scope="col">Original (never sent to the model)</th>
                </tr>
              </thead>
              <tbody>
                {d.removed.length ? (
                  d.removed.map((m) => (
                    <tr key={m.token}>
                      <td className={ui.typed}>{m.token}</td>
                      <td>{m.kind}</td>
                      <td className={ui.typed}>{m.original}</td>
                    </tr>
                  ))
                ) : (
                  <tr>
                    <td colSpan={3}>Nothing was removed. Check the request for identifiers the redactor missed.</td>
                  </tr>
                )}
              </tbody>
            </table>
          </Scroll>
          <span className="t-label">Request, redacted</span>
          <div className={ui.pre}>{d.request_redacted ?? "(deleted)"}</div>
          <span className="t-label">Notes, redacted</span>
          <div className={ui.pre}>{d.notes_redacted || "(none)"}</div>
        </Section>
      ) : null}

      {d && (open || d.internal_status === "failed" || d.internal_status === "queued") ? (
        <Section id="close" label="Close" labelledBy="h-close">
          <h2 className="t-h2" id="h-close">
            Close without a draft.
          </h2>
          <div className={ui.fieldset}>
            <div className={ui.fld}>
              <label htmlFor="close-msg">Note to the appraiser</label>
              <span className={ui.hint}>Optional. If you write one, it is emailed to {d.deliver_to}. A free draft that wasn&apos;t delivered is given back.</span>
              <textarea id="close-msg" className={`${ui.textarea} ${ui.short}`} rows={3} value={closeMsg} onChange={(e) => setCloseMsg(e.target.value)} />
            </div>
            <div className={ui.submitRow}>
              <button type="button" className={buttonClass("secondary")} disabled={busy} onClick={reject}>
                Close request
              </button>
            </div>
          </div>
        </Section>
      ) : null}
    </>
  );
}
