import type { CSSProperties, ReactNode } from "react";
import styles from "./Checks.module.css";

/** "does" items carry an X in entry blue; "never" items are hatched at the 4 px period. */
export type Check = { never?: boolean; text: ReactNode };

export function Checks({ items, className, style }: { items: Check[]; className?: string; style?: CSSProperties }) {
  return (
    <ul className={className ? `${styles.checks} ${className}` : styles.checks} style={style}>
      {items.map((it, i) => (
        <li key={i}>
          {it.never ? (
            <i className={`${styles.cb} ${styles.h}`} aria-hidden="true"></i>
          ) : (
            <i className={styles.cb} aria-hidden="true">
              X
            </i>
          )}
          <span>{it.text}</span>
        </li>
      ))}
    </ul>
  );
}
