"use client";

import { useEffect, useRef, useState, type FormEvent } from "react";
import { Section } from "@/components/Section";
import { buttonClass } from "@/components/Button";
import ui from "@/components/app/App.module.css";
import { api, errorText, query } from "@/lib/app-api";
import { useQueryParam } from "@/lib/use-query";

type State = { kind: "form" } | { kind: "sent"; email: string } | { kind: "verifying" } | { kind: "error"; text: string };

export function LoginForm() {
  const [email, setEmail] = useState("");
  const token = useQueryParam("token");
  const [state, setState] = useState<State>({ kind: "form" });
  const shown: State = token && state.kind === "form" ? { kind: "verifying" } : state;
  const [busy, setBusy] = useState(false);
  const msgRef = useRef<HTMLDivElement>(null);

  /* The emailed link lands here with ?token=...; the page posts it (scanners that prefetch links
     never run this, so they can't use up the link). */
  useEffect(() => {
    if (!token) return;
    api<{ redirect: string }>("/auth/verify", { body: { token } })
      .then((r) => {
        const next = query("next");
        window.location.replace(next.startsWith("/") && !next.startsWith("//") ? next : r.redirect);
      })
      .catch((e) => setState({ kind: "error", text: errorText(e) }));
  }, [token]);

  useEffect(() => {
    if (shown.kind !== "form") msgRef.current?.focus();
  }, [shown.kind]);

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim())) {
      setState({ kind: "error", text: "Check: that doesn't look like an email address." });
      return;
    }
    setBusy(true);
    try {
      await api("/auth/magic", { body: { email: email.trim() } });
      setState({ kind: "sent", email: email.trim() });
    } catch (err) {
      setState({ kind: "error", text: errorText(err) });
    } finally {
      setBusy(false);
    }
  }

  return (
    <Section id="signin" label="Sign in" labelledBy="h-signin" hero>
      <h1 className="t-display" id="h-signin">
        Sign in to your desk.
      </h1>
      <p className="lede">
        No password. Enter your email and we send you a link that signs you in. New here? The same link sets up
        your desk, and your first draft is free.
      </p>
      <div className="measure">
        {shown.kind === "verifying" ? (
          <div className={ui.notice} ref={msgRef} tabIndex={-1} role="status">
            Signing you in.
          </div>
        ) : null}
        {shown.kind === "sent" ? (
          <div className={ui.notice} ref={msgRef} tabIndex={-1} role="status">
            <b>Check your email.</b> A sign-in link is on its way to {shown.kind === "sent" ? shown.email : ""}. It works once and expires in 20
            minutes.
          </div>
        ) : null}
        {shown.kind === "error" ? (
          <div className={ui.notice} ref={msgRef} tabIndex={-1} role="alert">
            {shown.kind === "error" ? shown.text : ""}
          </div>
        ) : null}
        <form onSubmit={onSubmit} noValidate>
          <div className={ui.fieldset}>
            <div className={ui.fld}>
              <label htmlFor="email">Email (Required)</label>
              <span className={ui.hint} id="email-hint">
                The address you want drafts sent to.
              </span>
              <input
                id="email"
                className={ui.input}
                type="email"
                autoComplete="email"
                inputMode="email"
                aria-describedby="email-hint"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
              />
            </div>
            <div className={ui.submitRow}>
              <button type="submit" className={buttonClass()} disabled={busy}>
                Email me a sign-in link
              </button>
            </div>
          </div>
        </form>
      </div>
    </Section>
  );
}
