"use client";

import { useState, type FormEvent } from "react";
import { Box, Entry } from "@/components/Box";
import { buttonClass } from "@/components/Button";
import { Section } from "@/components/Section";
import { loadMe, useMe } from "@/components/app/AppNav";
import ui from "@/components/app/App.module.css";
import { api, errorText, hardNavigate, type Me } from "@/lib/app-api";

export function SettingsView() {
  const me = useMe();
  const [msg, setMsg] = useState("");

  async function portal() {
    try {
      const r = await api<{ url: string }>("/billing/portal", { body: {} });
      window.location.href = r.url;
    } catch (e) {
      setMsg(errorText(e));
    }
  }

  async function everywhere() {
    if (!window.confirm("Sign out on every device?")) return;
    await api("/auth/logout-everywhere", { body: {} }).catch(() => {});
    hardNavigate("/login");
  }

  return (
    <>
      <Section id="settings" label="Settings" labelledBy="h-settings" hero>
        <h1 className="t-display" id="h-settings">
          Settings.
        </h1>
        {msg ? (
          <div className={ui.notice} role="status">
            {msg}
          </div>
        ) : null}
        {me ? <SettingsForm key={me.user.email} me={me} onMessage={setMsg} /> : null}
      </Section>

      <Section id="account" label="Account" labelledBy="h-account">
        <h2 className="t-h2" id="h-account">
          Account and billing.
        </h2>
        {me ? (
          <Box label="Account">
            <Entry k="Email">{me.user.email}</Entry>
            <Entry k="Forward to">{me.account.forwarding_address}</Entry>
            <Entry k="Plan">{me.account.is_member ? "Founding member, $29 a month" : "Not a member"}</Entry>
            {me.account.paid_through_label ? (
              <Entry k={me.account.cancel_at_period_end ? "Ends" : "Renews"}>{me.account.paid_through_label}</Entry>
            ) : null}
          </Box>
        ) : null}
        <div className="ctas">
          {me?.account.has_billing ? (
            <button type="button" className={buttonClass()} onClick={portal}>
              Billing and cancel
            </button>
          ) : null}
          <button type="button" className={buttonClass("secondary")} onClick={everywhere}>
            Sign out everywhere
          </button>
        </div>
        <p className="t-small measure">
          Cancel any time on the billing page. You won&apos;t be charged again, and you can keep sending requests until
          the end of the month you&apos;ve paid for.
        </p>
      </Section>
    </>
  );
}

function SettingsForm({ me, onMessage }: { me: Me; onMessage: (m: string) => void }) {
  const [firstName, setFirstName] = useState(me.user.first_name);
  const [notes, setNotes] = useState(me.account.standing_notes);
  const [busy, setBusy] = useState(false);

  async function save(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    try {
      await api<Me>("/settings", { method: "PUT", body: { first_name: firstName, standing_notes: notes } });
      await loadMe(true);
      onMessage("Saved.");
    } catch (err) {
      onMessage(errorText(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <form onSubmit={save} noValidate>
      <div className={ui.fieldset}>
        <div className={ui.fld}>
          <label htmlFor="first">First name</label>
          <span className={ui.hint}>Used in the greeting of the emails Stip sends you.</span>
          <input id="first" className={ui.input} type="text" value={firstName} onChange={(e) => setFirstName(e.target.value)} />
        </div>
        <div className={ui.fld}>
          <label htmlFor="standing">Standing notes</label>
          <span className={ui.hint}>
            Applied to every draft: how you like replies to open, terms you use, things never to say. No assignment
            details here.
          </span>
          <textarea id="standing" className={`${ui.textarea} ${ui.short}`} rows={4} value={notes} onChange={(e) => setNotes(e.target.value)} />
        </div>
        <div className={ui.submitRow}>
          <button type="submit" className={buttonClass()} disabled={busy}>
            Save settings
          </button>
        </div>
      </div>
    </form>
  );
}
