import type { Metadata } from "next";
import { AppSheet } from "@/components/app/AppSheet";
import { QueueView } from "./QueueView";

export const metadata: Metadata = { title: "Review queue: Stip" };

export default function AdminPage() {
  return (
    <AppSheet formLine="Revision response desk · review queue" footer="Stip Form ST-3 · Review">
      <QueueView />
    </AppSheet>
  );
}
