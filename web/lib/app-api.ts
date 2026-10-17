/**
 * Browser-side client for the Stip backend. Every call goes to /api/... on this site, which
 * next.config.ts rewrites to the shared host's /stip/... (STIP_API_ORIGIN). Same origin, so the
 * httpOnly session cookie travels with it and the CSP connect-src stays 'self'.
 */

export type Me = {
  user: { email: string; first_name: string; role: string; is_admin: boolean };
  account: {
    forwarding_address: string;
    plan_status: string;
    is_member: boolean;
    free_draft_available: boolean;
    paid_through: string | null;
    paid_through_label: string;
    cancel_at_period_end: boolean;
    standing_notes: string;
    has_billing: boolean;
  };
};

export type Group = "answered" | "quick_fix" | "needs_input" | "independence";
export type DraftItem = { no: string; title: string; condition: string; group: Group; page: string; response: string };
export type Draft = { opening: string; items: DraftItem[]; closing: string };
export type Removed = { token: string; kind: "subject" | "loan" | "borrower"; original: string };

export type RequestSummary = {
  ref: string;
  source: string;
  status: string;
  received_ct: string;
  due_ct: string;
  sent_ct: string;
  delete_on: string;
  deleted: boolean;
  deleted_ct: string;
  items: number;
  flags: number;
  form: string;
  is_free: boolean;
  saved_to_library: boolean;
};

export type RequestDetail = RequestSummary & {
  removed: Removed[];
  removed_summary: string;
  request: string | null;
  notes: string | null;
  draft: Draft | null;
};

export type Due = {
  received_ct: string;
  due_ct: string;
  same_day: boolean;
  rule: string;
  age_minutes: number;
  age_label: string;
  minutes_to_due: number;
  state: "on_track" | "due_soon" | "overdue" | "met" | "late" | "closed";
  label: string;
};

export type GuardFinding = { rule: string; excerpt: string; where: string };
export type Guard = {
  version: string;
  blocked: boolean;
  findings: GuardFinding[];
  allowed: { excerpt: string; where: string; basis: string }[];
};

export type AdminItem = RequestSummary & {
  id: number;
  internal_status: string;
  account_email: string;
  deliver_to: string;
  due: Due;
  attempts: number;
  error_kind: string | null;
  warnings: string[];
  redaction_counts: Record<string, number>;
  guard: Guard | null;
  client_due: string;
  prompt_version: string | null;
};

export type AdminDetail = AdminItem & {
  request_redacted: string | null;
  notes_redacted: string | null;
  removed: Removed[];
  draft: Draft | null;
  draft_original: Draft | null;
  edited: boolean;
  restored_preview: Draft | null;
  feedback: string | null;
};

export type Queue = {
  now_ct: string;
  cutoff: { label: string; business_day: boolean; before_cutoff: boolean; minutes_left: number | null; cutoff_ct: string };
  counts: { open: number; review: number; blocked: number; failed: number; drafting: number; overdue: number; due_today_same_day: number };
  oldest_age_minutes: number;
  oldest_age_label: string;
  items: AdminItem[];
};

export type EventRow = { id: number; kind: string; level: string; detail: string; resolved: boolean; created_ct: string; account_id: number | null };

export type Overview = {
  accounts: {
    id: number;
    email: string;
    forwarding: string;
    plan_status: string;
    member: boolean;
    free_used: boolean;
    paid_through_ct: string;
    requests: number;
    sent: number;
    created_ct: string;
  }[];
  alerts: EventRow[];
  activity: EventRow[];
  week: { sent: number; on_time: number; ai_calls: number; ai_failures: number; input_tokens: number; output_tokens: number; avg_latency_ms: number };
  retention: { pending: number; recent: { ref: string; reason: string; deleted_ct: string; due_ct: string; fields: number }[] };
};

export type LibraryReply = { id: number; title: string; body: string; source_ref: string | null; created_ct: string; removed_summary?: string };

export class ApiError extends Error {
  constructor(
    public status: number,
    public code: string,
  ) {
    super(code);
  }
}

/** Plain words for the error codes the API returns. */
export const ERROR_TEXT: Record<string, string> = {
  not_signed_in: "Your session has ended. Sign in again.",
  link_expired: "That sign-in link has expired or was already used. Ask for a new one.",
  bad_email: "That doesn't look like an email address.",
  too_many_requests: "Too many tries. Wait a few minutes and try again.",
  request_required: "Paste the revision request first.",
  too_long: "That is longer than Stip accepts. Split it into two requests.",
  blocked_by_value_guard: "Blocked: the draft talks about changing the value. Edit it until the check passes.",
  not_in_review: "This request is not waiting for review.",
  nothing_to_save: "Only a sent reply can be saved to the library.",
  stripe_not_configured: "Billing isn't set up yet.",
  bad_draft: "Every item needs a response.",
  network: "Couldn't reach Stip. Check your connection and try again.",
};

export function errorText(e: unknown): string {
  if (e instanceof ApiError) return ERROR_TEXT[e.code] ?? `Something went wrong (${e.code}).`;
  return ERROR_TEXT.network;
}

export async function api<T>(path: string, init?: { method?: string; body?: unknown }): Promise<T> {
  let r: Response;
  try {
    r = await fetch(`/api${path}`, {
      method: init?.method ?? (init?.body !== undefined ? "POST" : "GET"),
      headers: init?.body !== undefined ? { "Content-Type": "application/json" } : undefined,
      body: init?.body !== undefined ? JSON.stringify(init.body) : undefined,
      credentials: "same-origin",
      cache: "no-store",
    });
  } catch {
    throw new ApiError(0, "network");
  }
  if (!r.ok) {
    let code = String(r.status);
    try {
      const j = await r.json();
      if (typeof j.detail === "string") code = j.detail;
    } catch {}
    if (r.status === 401 && typeof window !== "undefined" && !window.location.pathname.startsWith("/login")) {
      hardNavigate(`/login?next=${encodeURIComponent(window.location.pathname + window.location.search)}`);
    }
    throw new ApiError(r.status, code);
  }
  return (await r.json()) as T;
}

export const GROUP_LABEL: Record<Group, string> = {
  answered: "Answered",
  quick_fix: "Quick fix",
  needs_input: "Needs your input",
  independence: "Appraiser only",
};

export function groupTag(item: Pick<DraftItem, "group" | "page">): string {
  if (item.group === "answered" && item.page) return `Answered, p. ${item.page}`;
  return GROUP_LABEL[item.group] ?? item.group;
}

export function draftAsText(d: Draft): string {
  const parts: string[] = [];
  if (d.opening) parts.push(d.opening);
  for (const it of d.items) {
    const body = it.response
      .split("\n")
      .map((l) => (l.trimStart().startsWith(">") ? l.trimStart().slice(1).trim() : l))
      .join("\n");
    parts.push(`${it.no}. ${it.title ? it.title.replace(/\.$/, "") + ". " : ""}${body}`.trim());
  }
  if (d.closing) parts.push(d.closing);
  return parts.join("\n\n");
}

export function query(name: string): string {
  if (typeof window === "undefined") return "";
  return new URLSearchParams(window.location.search).get(name) ?? "";
}

/** Signed out: a full page load, so no client state from the session survives. */
export function hardNavigate(path: string) {
  window.location.href = path;
}
