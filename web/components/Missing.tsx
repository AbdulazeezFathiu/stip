import { config, open } from "@/lib/config";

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

/**
 * The legal footer's first line: "Stip. <address>. <reply email>". The postal address is optional (Stip's emails
 * are transactional, and cold email stays off until it exists), so a missing address is simply left out. Once Stip
 * is open (NEXT_PUBLIC_STIP_OPEN=1) a missing reply email still shows its "not configured" marker.
 */
export function LegalLine() {
  const { businessAddress, replyEmail } = config;
  if (open) {
    return (
      <p>
        Stip.{businessAddress ? <> {businessAddress}.</> : null} <MailLink email={replyEmail} />
      </p>
    );
  }
  return (
    <p>
      Stip.{businessAddress ? <> {businessAddress}.</> : null}
      {replyEmail ? (
        <>
          {" "}
          <a href={`mailto:${replyEmail}`}>{replyEmail}</a>
        </>
      ) : null}
    </p>
  );
}
