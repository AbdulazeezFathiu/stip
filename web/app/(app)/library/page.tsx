import type { Metadata } from "next";
import { AppSheet } from "@/components/app/AppSheet";
import { LibraryView } from "./LibraryView";

export const metadata: Metadata = { title: "Library: Stip" };

export default function LibraryPage() {
  return (
    <AppSheet formLine="Revision response desk · reply library" footer="Stip Form ST-2 · Library">
      <LibraryView />
    </AppSheet>
  );
}
