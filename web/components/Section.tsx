import type { ReactNode } from "react";
import styles from "./Section.module.css";

type Props = {
  id: string;
  /** The margin label, read bottom to top on desktop, across the top on phones. */
  label: string;
  /** id of the section's h2 (or h1), which carries the accessible name. */
  labelledBy: string;
  hero?: boolean;
  /** Body without padding, for full-bleed grids. */
  flush?: boolean;
  children: ReactNode;
};

export function Section({ id, label, labelledBy, hero, flush, children }: Props) {
  return (
    <section className={hero ? `${styles.sec} ${styles.hero}` : styles.sec} id={id} aria-labelledby={labelledBy}>
      <div className={styles.ml} aria-hidden="true">
        {label}
      </div>
      <div className={flush ? `${styles.bd} ${styles.flush}` : styles.bd}>{children}</div>
    </section>
  );
}
