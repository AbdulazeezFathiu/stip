"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { buttonClass } from "@/components/Button";
import { Section } from "@/components/Section";
import { Scroll } from "@/components/app/Scroll";
import ui from "@/components/app/App.module.css";
import { api, errorText, type AdminItem, type Overview, type Queue } from "@/lib/app-api";

const STATUS: Record<string, string> = {
  queued: "Drafting",
  drafting: "Drafting",
  review: "Ready to review",
  blocked: "Blocked: value",
  failed: "Draft failed",
};

export function StatusTag({ status }: { status: string }) {
  const inv = status === "blocked" || status === "failed";
  return <span className={`${ui.tag} ${inv ? ui.inv : ""}`}>{STATUS[status] ?? status}</span>;
}

export function DueTag({ item }: { item: AdminItem }) {
  const d = item.due;
  return (
    <>
      <span className={`${ui.tag} ${d.state === "overdue" ? ui.inv : d.state === "due_soon" ? "" : ui.dash}`}>{d.label}</span>
      <div className="t-small">
        {d.same_day ? "Same day" : "Next business day"} · due {d.due_ct}
      </div>
    </>
  );
}

export function QueueView() {
  const [q, setQ] = useState<Queue | null>(null);
  const [o, setO] = useState<Overview | null>(null);
  const [err, setErr] = useState("");

  const load = useCallback(() => {
    api<Queue>("/admin/queue").then(setQ, (e) => setErr(errorText(e)));
    api<Overview>("/admin/overview").then(setO, () => {});
  }, []);
  useEffect(() => {
    load();
    const t = window.setInterval(load, 60_000); // keeps the cutoff clock and ages current
    return () => window.clearInterval(t);
  }, [load]);

  async function resolve(id: number) {
    await api(`/admin/events/${id}/resolve`, { body: {} }).catch(() => {});
    load();
  }

  return (
    <>
      <Section id="queue" label="Review queue" labelledBy="h-queue" hero>
        <span className="t-label">{q ? `Now ${q.now_ct}` : "Loading"}</span>
        <h1 className="t-display" id="h-queue">
          Review queue.
        </h1>
        {err ? <div className={ui.notice}>{err}</div> : null}
        {q ? (
          <>
            <div className={`${ui.strip} ${ui.s4}`} aria-live="polite">
              <div>
                <span className="t-label">Same-day cutoff</span>
                <b>{q.cutoff.label}</b>
              </div>
              <div>
                <span className="t-label">Open</span>
                <b className={ui.big}>{q.counts.open}</b>
              </div>
              <div>
                <span className="t-label">Oldest in queue</span>
                <b className={ui.big}>{q.oldest_age_label || "0 min"}</b>
              </div>
              <div>
                <span className="t-label">Overdue · blocked · failed</span>
                <b className={ui.big}>
                  {q.counts.overdue} · {q.counts.blocked} · {q.counts.failed}
                </b>
              </div>
            </div>
            <QueueTable items={q.items} />
          </>
        ) : null}
      </Section>

      {o ? (
        <>
          <Section id="alerts" label="Alerts" labelledBy="h-alerts">
            <h2 className="t-h2" id="h-alerts">
              Alerts.
            </h2>
            {o.alerts.length ? (
              <Scroll label="Alerts">
                <table className={ui.table}>
                  <thead>
                    <tr>
                      <th scope="col">When</th>
                      <th scope="col">What</th>
                      <th scope="col">Detail</th>
                      <th scope="col">
                        <span className="vh">Resolve</span>
                      </th>
                    </tr>
                  </thead>
                  <tbody>
                    {o.alerts.map((e) => (
                      <tr key={e.id}>
                        <td>{e.created_ct}</td>
                        <td className={ui.typed}>{e.kind}</td>
                        <td>{e.detail}</td>
                        <td>
                          <button type="button" className={buttonClass("secondary", "sm")} onClick={() => resolve(e.id)}>
                            Resolve
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </Scroll>
            ) : (
              <div className={ui.notice}>No open alerts.</div>
            )}
          </Section>

          <Section id="week" label="This week" labelledBy="h-week">
            <h2 className="t-h2" id="h-week">
              The last 7 days.
            </h2>
            <div className={`${ui.strip} ${ui.s4}`}>
              <div>
                <span className="t-label">Drafts sent</span>
                <b className={ui.big}>{o.week.sent}</b>
              </div>
              <div>
                <span className="t-label">On time</span>
                <b className={ui.big}>
                  {o.week.on_time} of {o.week.sent}
                </b>
              </div>
              <div>
                <span className="t-label">AI calls · failed</span>
                <b className={ui.big}>
                  {o.week.ai_calls} · {o.week.ai_failures}
                </b>
              </div>
              <div>
                <span className="t-label">Tokens in · out · avg ms</span>
                <b>
                  {o.week.input_tokens} · {o.week.output_tokens} · {o.week.avg_latency_ms}
                </b>
              </div>
            </div>
            <span className="t-label">Retention</span>
            <p className="t-small">
              {o.retention.pending} request(s) waiting for their deletion date. Most recent deletions:
            </p>
            <Scroll label="Recent deletions">
              <table className={ui.table}>
                <thead>
                  <tr>
                    <th scope="col">Request</th>
                    <th scope="col">Deleted</th>
                    <th scope="col">Due by</th>
                    <th scope="col">Reason</th>
                    <th scope="col">Fields</th>
                  </tr>
                </thead>
                <tbody>
                  {o.retention.recent.length ? (
                    o.retention.recent.map((d, i) => (
                      <tr key={i}>
                        <td className={ui.typed}>{d.ref || "inbound email"}</td>
                        <td>{d.deleted_ct}</td>
                        <td>{d.due_ct}</td>
                        <td>{d.reason}</td>
                        <td>{d.fields}</td>
                      </tr>
                    ))
                  ) : (
                    <tr>
                      <td colSpan={5}>None yet.</td>
                    </tr>
                  )}
                </tbody>
              </table>
            </Scroll>
          </Section>

          <Section id="accounts" label="Accounts" labelledBy="h-accounts">
            <h2 className="t-h2" id="h-accounts">
              Accounts.
            </h2>
            <Scroll label="Accounts">
              <table className={ui.table}>
                <thead>
                  <tr>
                    <th scope="col">Email</th>
                    <th scope="col">Address</th>
                    <th scope="col">Plan</th>
                    <th scope="col">Paid through</th>
                    <th scope="col">Requests · sent</th>
                    <th scope="col">Since</th>
                  </tr>
                </thead>
                <tbody>
                  {o.accounts.map((a) => (
                    <tr key={a.id}>
                      <td>{a.email}</td>
                      <td className={ui.typed}>{a.forwarding}</td>
                      <td>
                        <span className={`${ui.tag} ${a.member ? "" : ui.dash}`}>
                          {a.member ? "Member" : a.free_used ? "Free used" : "Free"}
                        </span>
                        <div className="t-small">{a.plan_status}</div>
                      </td>
                      <td>{a.paid_through_ct}</td>
                      <td>
                        {a.requests} · {a.sent}
                      </td>
                      <td>{a.created_ct}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </Scroll>
          </Section>

          <Section id="activity" label="Activity" labelledBy="h-activity">
            <h2 className="t-h2" id="h-activity">
              Recent activity.
            </h2>
            <Scroll label="Recent activity">
              <table className={ui.table}>
                <tbody>
                  {o.activity.map((e) => (
                    <tr key={e.id}>
                      <td>{e.created_ct}</td>
                      <td className={ui.typed}>{e.kind}</td>
                      <td>{e.detail}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </Scroll>
          </Section>
        </>
      ) : null}
    </>
  );
}

function QueueTable({ items }: { items: AdminItem[] }) {
  if (!items.length)
    return (
      <div className={ui.tableWrap}>
        <div className={ui.empty}>The queue is empty.</div>
      </div>
    );
  return (
    <Scroll label="Open requests">
      <table className={ui.table}>
        <thead>
          <tr>
            <th scope="col">Request</th>
            <th scope="col">Status</th>
            <th scope="col">Due</th>
            <th scope="col">Age</th>
            <th scope="col">Received</th>
            <th scope="col">Appraiser</th>
            <th scope="col">Items · flags</th>
          </tr>
        </thead>
        <tbody>
          {items.map((it) => (
            <tr key={it.ref}>
              <td>
                <Link href={`/admin/request?ref=${it.ref}`} className={ui.typed}>
                  {it.ref}
                </Link>
                {it.is_free ? <div className="t-small">Free draft</div> : null}
              </td>
              <td>
                <StatusTag status={it.internal_status} />
                {it.warnings.length ? <div className="t-small">{it.warnings.join(", ")}</div> : null}
              </td>
              <td>
                <DueTag item={it} />
              </td>
              <td>{it.due.age_label}</td>
              <td>{it.due.received_ct}</td>
              <td>{it.account_email}</td>
              <td>
                {it.items} · {it.flags}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </Scroll>
  );
}
