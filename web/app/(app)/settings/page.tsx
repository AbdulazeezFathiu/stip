import type { Metadata } from "next";
import { AppSheet } from "@/components/app/AppSheet";
import { SettingsView } from "./SettingsView";

export const metadata: Metadata = { title: "Settings: Stip" };

export default function SettingsPage() {
  return (
    <AppSheet formLine="Revision response desk · settings" footer="Stip Form ST-2 · Settings">
      <SettingsView />
    </AppSheet>
  );
}
