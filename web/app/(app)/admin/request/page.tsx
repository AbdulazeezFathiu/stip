import type { Metadata } from "next";
import { AppSheet } from "@/components/app/AppSheet";
import { ReviewView } from "./ReviewView";

export const metadata: Metadata = { title: "Review: Stip" };

export default function AdminRequestPage() {
  return (
    <AppSheet formLine="Revision response desk · review" footer="Stip Form ST-3 · Review">
      <ReviewView />
    </AppSheet>
  );
}
