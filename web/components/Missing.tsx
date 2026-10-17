/**
 * Shown wherever a {{PLACEHOLDER}} env value is missing, so an unconfigured build is
 * obvious on sight and never renders a broken link. See lib/config.ts.
 */
export function Missing({ env }: { env: string }) {
  return <span className="missing">not configured: {env}</span>;
}

/** An email address as a mailto link, or the "not configured" marker. */
export function MailLink({ email }: { email: string | null }) {
  if (!email) return <Missing env="NEXT_PUBLIC_REPLY_EMAIL" />;
  return <a href={`mailto:${email}`}>{email}</a>;
}

/** Plain text from config, or the "not configured" marker. */
export function Value({ value, env }: { value: string | null; env: string }) {
  return value ? <>{value}</> : <Missing env={env} />;
}
