import Link from "next/link";
import type { ReactNode } from "react";
import styles from "./Button.module.css";
import { Missing } from "./Missing";

type Variant = "primary" | "secondary";

export function buttonClass(variant: Variant = "primary", size?: "sm", extra?: string) {
  return [styles.btn, variant === "secondary" && styles.secondary, size === "sm" && styles.sm, extra]
    .filter(Boolean)
    .join(" ");
}

type LinkProps = {
  /** An in-page anchor ("#draft"), a route ("/samples", "/#draft") or an absolute URL. `null` = not configured. */
  href: string | null;
  variant?: Variant;
  size?: "sm";
  className?: string;
  /** Env var to name in the "not configured" state when href is null. */
  envName?: string;
  children: ReactNode;
};

export function ButtonLink({ href, variant, size, className, envName, children }: LinkProps) {
  const cls = buttonClass(variant, size, className);
  if (href === null) {
    return (
      <>
        <span className={`${cls} ${styles.off}`} aria-disabled="true">
          {children}
        </span>
        <Missing env={envName ?? "link"} />
      </>
    );
  }
  if (href.startsWith("/")) {
    return (
      <Link className={cls} href={href}>
        {children}
      </Link>
    );
  }
  return (
    <a className={cls} href={href}>
      {children}
    </a>
  );
}
