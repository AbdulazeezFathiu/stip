import type { Metadata } from "next";
import { AppSheet } from "@/components/app/AppSheet";
import { Desk } from "./Desk";

export const metadata: Metadata = { title: "Your desk: Stip" };

export default function DashboardPage() {
  return (
    <AppSheet formLine="Revision response desk · your desk" footer="Stip Form ST-2 · Desk">
      <Desk />
    </AppSheet>
  );
}
