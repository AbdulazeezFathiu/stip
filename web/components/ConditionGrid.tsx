import type { ReactNode } from "react";
import { GroupTag } from "./GroupTag";
import styles from "./ConditionGrid.module.css";

/* The comparables grid reused for revision requests (DESIGN.md 5.5). Every grid ends
   with the hatched "Appraiser only" value row and a blank signature strip. */

export type Meta = { request: string; client: string; subject: string; loan: string; form: string };

export function GridMeta({ meta }: { meta: Meta }) {
  const cells: [string, string][] = [
    ["Request", meta.request],
    ["Client", meta.client],
    ["Subject", meta.subject],
    ["Loan", meta.loan],
    ["Form", meta.form],
  ];
  return (
    <div className={`${styles.meta} ${styles.metaTop}`}>
      {cells.map(([k, v]) => (
        <div key={k}>
          <span className="t-label">{k}</span>
          <b>{v}</b>
        </div>
      ))}
    </div>
  );
}

export function GridNote({ children }: { children: ReactNode }) {
  return <p className={styles.cgNote}>{children}</p>;
}

/** A labelled line above the grid ("Opening line"). */
export function GridOpening({ children }: { children: ReactNode }) {
  return (
    <div className={styles.cgOpen}>
      <span className="t-label">Opening line</span>
      {children}
    </div>
  );
}

export function GridHead() {
  return (
    <div className={styles.cgHead} aria-hidden="true">
      <div className="t-label">No</div>
      <div className="t-label">Condition, as received</div>
      <div className="t-label">Group</div>
      <div className="t-label">Drafted response, edit before signing</div>
    </div>
  );
}

type RowProps = { n: string; condition: string; group: string; children: ReactNode };

export function GridRow({ n, condition, group, children }: RowProps) {
  return (
    <div className={styles.cgRow}>
      <div className={styles.n}>{n}</div>
      <div className={styles.c}>
        <span className="vh">Condition: </span>
        {condition}
      </div>
      <div className={styles.g}>
        <span className="vh">Group: </span>
        <GroupTag>{group}</GroupTag>
      </div>
      <div className={styles.r}>
        <span className="vh">Drafted response: </span>
        {children}
      </div>
    </div>
  );
}

export function GridClosing({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div className={styles.cgClose}>
      <span className="t-label">{label}</span>
      {children}
    </div>
  );
}

/** The value row: hatched, "Appraiser only". Never a figure inside it. */
export function GridValue() {
  return (
    <div
      className={styles.cgValue}
      role="img"
      aria-label="Opinion of value: hatched out. Appraiser only. Not read, suggested or written by Stip."
    >
      <div className={styles.lab} aria-hidden="true">
        <span className="t-label">Opinion of value</span>
        <br />
        Reported from your notes. Stip writes no figure.
      </div>
      <div className={styles.hz} aria-hidden="true">
        <span>Appraiser only. Not read, suggested or written by Stip.</span>
      </div>
    </div>
  );
}

export type Summary = { items: number; answered: number; quickFix: number; input: number; appraiserOnly: number; flags: number };

export function GridSummary({ s }: { s: Summary }) {
  const cells: [string, number][] = [
    ["Items", s.items],
    ["Answered", s.answered],
    ["Quick fix", s.quickFix],
    ["Your input", s.input],
    ["Appraiser only", s.appraiserOnly],
    ["Flags", s.flags],
  ];
  return (
    <div className={styles.cgSum}>
      {cells.map(([k, v]) => (
        <div key={k} className="t-label">
          {k}
          <b>{v}</b>
        </div>
      ))}
    </div>
  );
}

/** The appraiser signs. Stip never does. */
export function SignatureStrip() {
  return (
    <div className={styles.cgSig} aria-label="Signature strip, left blank for the appraiser">
      <div>
        <span className="t-label">Appraiser signature</span>
      </div>
      <div>
        <span className="t-label">State certification #</span>
      </div>
      <div>
        <span className="t-label">Date of response</span>
      </div>
    </div>
  );
}

export function Inset({ children }: { children: ReactNode }) {
  return <div className={styles.inset}>{children}</div>;
}
