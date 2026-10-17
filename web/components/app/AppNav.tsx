"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useSyncExternalStore } from "react";
import { buttonClass } from "@/components/Button";
import styles from "@/components/Sheet.module.css";
import { api, hardNavigate, type Me } from "@/lib/app-api";

/* One /me request shared by every component on the page. */
let mePromise: Promise<Me | null> | null = null;
let meValue: Me | null | undefined;
const listeners = new Set<() => void>();

export function loadMe(force = false): Promise<Me | null> {
  // The sign-in page has no session to ask about.
  if (typeof window !== "undefined" && window.location.pathname.startsWith("/login")) {
    meValue = null;
    return Promise.resolve(null);
  }
  if (!mePromise || force) {
    mePromise = api<Me>("/me")
      .then((m) => m, () => null)
      .then((m) => {
        meValue = m;
        listeners.forEach((l) => l());
        return m;
      });
  }
  return mePromise;
}

/** undefined while loading, null when signed out. */
export function useMe(): Me | null | undefined {
  const value = useSyncExternalStore(
    (cb) => {
      listeners.add(cb);
      return () => listeners.delete(cb);
    },
    () => meValue,
    () => undefined,
  );
  useEffect(() => {
    loadMe();
  }, []);
  return value;
}

export function FileNo() {
  const me = useMe();
  const local = me?.account.forwarding_address.split("@")[0];
  return <b>{local ?? "yours"}</b>;
}

export function AppNav() {
  const me = useMe();
  const path = usePathname();

  async function signOut() {
    try {
      await api("/auth/logout", { method: "POST", body: {} });
    } catch {}
    hardNavigate("/login");
  }

  const links = [
    { href: "/dashboard", label: "Desk" },
    { href: "/library", label: "Library" },
    { href: "/settings", label: "Settings" },
    ...(me?.user.is_admin ? [{ href: "/admin", label: "Review queue" }] : []),
  ];
  return (
    <nav className={styles.nav} aria-label="Desk" style={{ display: "flex" }}>
      {links.map((l) => (
        <Link key={l.href} href={l.href} aria-current={path === l.href ? "page" : undefined}>
          {l.label}
        </Link>
      ))}
      {me ? (
        <button type="button" onClick={signOut} className={buttonClass("secondary", "sm")}>
          Sign out
        </button>
      ) : null}
      <span className={styles.sp}></span>
      <Link href="/dashboard#paste" className={`${buttonClass("primary", "sm")} ${styles.navBtn}`}>
        New request
      </Link>
    </nav>
  );
}
