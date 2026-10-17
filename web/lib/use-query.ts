"use client";

import { useSyncExternalStore } from "react";
import { query } from "./app-api";

/** A query-string value on a static page: "" during prerender, the real value in the browser. */
export function useQueryParam(name: string): string {
  return useSyncExternalStore(
    () => () => {},
    () => query(name),
    () => "",
  );
}
