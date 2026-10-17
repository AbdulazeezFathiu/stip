import type { Metadata } from "next";
import { AppSheet } from "@/components/app/AppSheet";
import { RequestView } from "./RequestView";

export const metadata: Metadata = { title: "Request: Stip" };

export default function RequestPage() {
  return (
    <AppSheet formLine="Revision response desk · request" footer="Stip Form ST-2 · Request">
      <RequestView />
    </AppSheet>
  );
}
