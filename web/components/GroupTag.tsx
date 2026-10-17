import styles from "./GroupTag.module.css";

/** `appraiserOnly` is the independence-concern tag: ink fill, paper text, on a hatched cell. */
export function GroupTag({ children, appraiserOnly }: { children: string; appraiserOnly?: boolean }) {
  return <span className={appraiserOnly ? `${styles.gtag} ${styles.v}` : styles.gtag}>{children}</span>;
}
