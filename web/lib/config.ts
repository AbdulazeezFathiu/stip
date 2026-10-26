/**
 * Every {{PLACEHOLDER}} from the HTML site, read from the environment in one place.
 *
 * Pages are statically rendered, so these are read at build time. A value that is
 * missing (or malformed) comes back as `null`, and the page renders a visible
 * "not configured" marker in its place instead of a broken link.
 *
 * NEXT_PUBLIC_ is used only for the values the browser acts on: the reply address
 * and intake endpoint the free-draft form sends to, and the Stripe payment link.
 */

const EMAIL = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
const HTTPS = /^https:\/\//;

function text(v: string | undefined): string | null {
  const t = (v ?? "").trim();
  return t && !t.startsWith("{{") ? t : null;
}
function email(v: string | undefined): string | null {
  const t = text(v);
  return t && EMAIL.test(t) ? t : null;
}
function https(v: string | undefined): string | null {
  const t = text(v);
  return t && HTTPS.test(t) ? t.replace(/\/+$/, "") || t : null;
}
function httpsExact(v: string | undefined): string | null {
  const t = text(v);
  return t && HTTPS.test(t) ? t : null;
}

export type SiteConfig = {
  /** {{REPLY_EMAIL}}: the requests inbox, e.g. drafts@stiphq.com */
  replyEmail: string | null;
  /** PERSONA_NAME: the Stip contact name (a name only; never framed as founder or as the reviewer) */
  personaName: string | null;
  /** CONTACT_EMAIL: where questions about Stip itself go (the persona's inbox, not the requests inbox) */
  contactEmail: string | null;
  /** {{STRIPE_PAYMENT_LINK}}: the $29/month founding membership Payment Link */
  stripePaymentLink: string | null;
  /** {{BUSINESS_ADDRESS}}: postal address for the legal footer */
  businessAddress: string | null;
  /** {{SITE_URL}}: canonical origin, e.g. https://stiphq.com (no trailing slash) */
  siteUrl: string | null;
  /** {{INTAKE_ENDPOINT}}: leave unset to use mailto. An https:// URL switches the form to POST JSON. */
  intakeEndpoint: string | null;
};

/**
 * NEXT_PUBLIC_STIP_OPEN: "1" when the backend is live and Stip takes requests and payments.
 * Anything else (the default) is "opening soon" mode: the free-draft form and the Join link are replaced by an
 * "Opening in early November" panel, and no "not configured" marker is shown anywhere. STIP-GO-LIVE.md has the flip.
 */
export function isOpen(v: string | undefined = process.env.NEXT_PUBLIC_STIP_OPEN): boolean {
  return (v ?? "").trim() === "1";
}
export const open = isOpen();

export const config: SiteConfig = {
  replyEmail: email(process.env.NEXT_PUBLIC_REPLY_EMAIL),
  personaName: text(process.env.PERSONA_NAME),
  contactEmail: email(process.env.CONTACT_EMAIL),
  stripePaymentLink: httpsExact(process.env.NEXT_PUBLIC_STRIPE_PAYMENT_LINK),
  businessAddress: text(process.env.BUSINESS_ADDRESS),
  siteUrl: https(process.env.SITE_URL),
  intakeEndpoint: httpsExact(process.env.NEXT_PUBLIC_INTAKE_ENDPOINT),
};

/** Env var names, used by the "not configured" marker so the fix is obvious. */
export const ENV_NAMES = {
  replyEmail: "NEXT_PUBLIC_REPLY_EMAIL",
  personaName: "PERSONA_NAME",
  contactEmail: "CONTACT_EMAIL",
  stripePaymentLink: "NEXT_PUBLIC_STRIPE_PAYMENT_LINK",
  businessAddress: "BUSINESS_ADDRESS",
  siteUrl: "SITE_URL",
  intakeEndpoint: "NEXT_PUBLIC_INTAKE_ENDPOINT",
} as const satisfies Record<keyof SiteConfig, string>;

/** Values that must be set before a production deploy. INTAKE_ENDPOINT, PERSONA_NAME and CONTACT_EMAIL are
 * optional: the contact line is left out until both are set. BUSINESS_ADDRESS is optional too: the footer leaves
 * it out until a postal address exists (it gates cold email, not the site). */
export function missingRequired(c: SiteConfig = config): string[] {
  const required: (keyof SiteConfig)[] = [
    "replyEmail",
    "stripePaymentLink",
    "siteUrl",
  ];
  return required.filter((k) => c[k] === null).map((k) => ENV_NAMES[k]);
}

/** Origin of the intake endpoint, for the CSP connect-src. */
export function endpointOrigin(c: SiteConfig = config): string | null {
  if (!c.intakeEndpoint) return null;
  try {
    return new URL(c.intakeEndpoint).origin;
  } catch {
    return null;
  }
}
