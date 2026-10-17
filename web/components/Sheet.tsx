import Link from "next/link";
import type { ReactNode } from "react";
import { ButtonLink } from "./Button";
import { MailLink, Value } from "./Missing";
import { config, ENV_NAMES } from "@/lib/config";
import styles from "./Sheet.module.css";

type NavLink = { href: string; label: string };

type Props = {
  /** Where the wordmark goes: "#top" on the landing page, "/" elsewhere. */
  homeHref: string;
  formLine: string;
  fileNo: string;
  navLabel: string;
  nav: NavLink[];
  /** Where "Free draft" / "Get a free draft" point. */
  draftHref: string;
  footerLeft: string;
  legalNote: string;
  children: ReactNode;
};

function NavA({ href, className, label, children }: { href: string; className?: string; label?: string; children: ReactNode }) {
  return href.startsWith("/") ? (
    <Link href={href} className={className} aria-label={label}>
      {children}
    </Link>
  ) : (
    <a href={href} className={className} aria-label={label}>
      {children}
    </a>
  );
}

/** The form sheet: header, nav, main, form footer line, then the legal footer on the desk. */
export function Sheet({ homeHref, formLine, fileNo, navLabel, nav, draftHref, footerLeft, legalNote, children }: Props) {
  return (
    <>
      <a className="skip" href="#main">
        Skip to content
      </a>
      <div className={styles.sheet}>
        <header className={styles.hd}>
          <NavA href={homeHref} className={styles.mark} label="Stip, home">
            Stip
          </NavA>
          <div className={styles.formline}>
            <span className="t-label">{formLine}</span>
          </div>
          <div className={styles.file} aria-hidden="true">
            <span className="t-label">File #</span>
            <b>{fileNo}</b>
          </div>
          <ButtonLink href={draftHref} size="sm" className={styles.hdBtn}>
            Free draft
          </ButtonLink>
        </header>
        <nav className={styles.nav} aria-label={navLabel}>
          {nav.map((l) => (
            <NavA key={l.href} href={l.href}>
              {l.label}
            </NavA>
          ))}
          <span className={styles.sp}></span>
          <ButtonLink href={draftHref} size="sm" className={styles.navBtn}>
            Get a free draft
          </ButtonLink>
        </nav>

        <main id="main">{children}</main>

        <div className={styles.ft} aria-hidden="true">
          <span>{footerLeft}</span>
          <span>Page 1 of 1</span>
        </div>
      </div>

      <footer className={styles.legal}>
        <p>
          Stip. <Value value={config.businessAddress} env={ENV_NAMES.businessAddress} />.{" "}
          <MailLink email={config.replyEmail} />
        </p>
        <p>{legalNote}</p>
      </footer>
    </>
  );
}
