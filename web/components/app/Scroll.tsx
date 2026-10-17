import type { ReactNode } from "react";
import ui from "./App.module.css";

/** A ruled table frame that scrolls sideways on phones; focusable so keyboard users can scroll it. */
export function Scroll({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div className={ui.tableWrap} tabIndex={0} role="region" aria-label={label}>
      {children}
    </div>
  );
}
