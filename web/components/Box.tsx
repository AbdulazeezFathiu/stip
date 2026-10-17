import type { ReactNode } from "react";
import styles from "./Box.module.css";

export function Box({ label, children }: { label: ReactNode; children: ReactNode }) {
  return (
    <div className={styles.box}>
      <span className="t-label">{label}</span>
      {children}
    </div>
  );
}

/** "(sample, invented)" tag for a box label. */
export function SampleTag() {
  return <span className={styles.sampleTag}>(sample, invented)</span>;
}

/** A key cell in label type and a value cell in typed blue. */
export function Entry({ k, children }: { k: string; children: ReactNode }) {
  return (
    <div className={styles.entry}>
      <span className="t-label">{k}</span>
      <span className="t-typed">{children}</span>
    </div>
  );
}

/** The reconciliation box, hatched out: the signature element. No figure ever goes in it. */
export function ValueBox() {
  return (
    <div
      className={styles.box}
      role="img"
      aria-label="Reconciliation box, hatched out. Appraiser only. Never read, suggested or written by Stip."
    >
      <span className="t-label" aria-hidden="true">
        Reconciliation
      </span>
      <div className={styles.vrow} aria-hidden="true">
        <span>Indicated value by sales comparison approach $</span>
        <i></i>
      </div>
      <div className={styles.vrow} aria-hidden="true">
        <span>Opinion of market value, as of the effective date $</span>
        <i></i>
      </div>
      <div className={styles.only} aria-hidden="true">
        Appraiser only. Never read, suggested or written by Stip.
      </div>
    </div>
  );
}
