import Link from "next/link";
import type { ReactNode } from "react";
import { ButtonLink } from "./Button";
import { LegalLine } from "./Missing";
import { open } from "@/lib/config";
import styles from "./Sheet.module.css";

type NavLink = { href: string; label: string };

type Props = {
  /** Where the wordmark goes: "#top" on the landing page, "/" elsewhere. */
  homeHref: string;
  formLine: string;
  /** The "File #" cell. Left out when not given. */
  fileNo?: string;
  navLabel: string;
  nav: NavLink[];
  /** Where "Free draft" / "Get a free draft" point (labelled "Opening soon" until NEXT_PUBLIC_STIP_OPEN=1). */
  draftHref: string;
  /** The form footer line ("Stip Form ST-1 ..."). Left out when not given. */
  footerLeft?: string;
  legalNote: string;
  /** Extra links in the legal footer, e.g. privacy and terms. */
  legalLinks?: NavLink[];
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
export function Sheet({
  homeHref,
  formLine,
  fileNo,
  navLabel,
  nav,
  draftHref,
  footerLeft,
  legalNote,
  legalLinks,
  children,
}: Props) {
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
          {fileNo ? (
            <div className={styles.file} aria-hidden="true">
              <span className="t-label">File #</span>
              <b>{fileNo}</b>
            </div>
          ) : null}
          <ButtonLink href={draftHref} size="sm" className={styles.hdBtn}>
            {open ? "Free draft" : "Opening soon"}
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
            {open ? "Get a free draft" : "Opening soon"}
          </ButtonLink>
        </nav>

        <main id="main">{children}</main>

        {footerLeft ? (
          <div className={styles.ft} aria-hidden="true">
            <span>{footerLeft}</span>
            <span>Page 1 of 1</span>
          </div>
        ) : null}
      </div>

      <footer className={styles.legal}>
        <LegalLine />
        <p>{legalNote}</p>
        {legalLinks?.length ? (
          <p>
            {legalLinks.map((l, i) => (
              <span key={l.href}>
                {i > 0 ? " · " : null}
                <NavA href={l.href}>{l.label}</NavA>
              </span>
            ))}
          </p>
        ) : null}
      </footer>
    </>
  );
}
