import { config, ENV_NAMES, open } from "@/lib/config";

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
 * The legal footer's first line: "Stip. <address>. <reply email>". Once Stip is open (NEXT_PUBLIC_STIP_OPEN=1)
 * a missing value shows its "not configured" marker as before; in opening-soon mode it is simply left out.
 */
export function LegalLine() {
  const { businessAddress, replyEmail } = config;
  if (open) {
    return (
      <p>
        Stip. <Value value={businessAddress} env={ENV_NAMES.businessAddress} />. <MailLink email={replyEmail} />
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
