import Link from "next/link";
import type { ReactNode } from "react";
import { MailLink, Value } from "@/components/Missing";
import { config, ENV_NAMES } from "@/lib/config";
import styles from "@/components/Sheet.module.css";
import { AppNav, FileNo } from "./AppNav";

/** The form sheet for the signed-in app (DESIGN.md 11.1): same header, rules and footers as the site,
    with the desk's own nav and form number. */
export function AppSheet({ formLine, footer, children }: { formLine: string; footer: string; children: ReactNode }) {
  return (
    <>
      <a className="skip" href="#main">
        Skip to content
      </a>
      <div className={styles.sheet}>
        <header className={styles.hd}>
          <Link href="/" className={styles.mark} aria-label="Stip, home">
            Stip
          </Link>
          <div className={styles.formline}>
            <span className="t-label">{formLine}</span>
          </div>
          <div className={styles.file}>
            <span className="t-label">File #</span>
            <FileNo />
          </div>
        </header>
        <AppNav />
        <main id="main">{children}</main>
        <div className={styles.ft} aria-hidden="true">
          <span>{footer}</span>
          <span>Page 1 of 1</span>
        </div>
      </div>
      <footer className={styles.legal}>
        <p>
          Stip. <Value value={config.businessAddress} env={ENV_NAMES.businessAddress} />.{" "}
          <MailLink email={config.replyEmail} />
        </p>
        <p>Not affiliated with Fannie Mae, Freddie Mac, The Appraisal Foundation or any AMC.</p>
      </footer>
    </>
  );
}
