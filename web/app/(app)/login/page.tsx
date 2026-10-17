import type { Metadata } from "next";
import { AppSheet } from "@/components/app/AppSheet";
import { LoginForm } from "./LoginForm";

export const metadata: Metadata = { title: "Sign in: Stip" };

export default function LoginPage() {
  return (
    <AppSheet formLine="Revision response desk · sign in" footer="Stip Form ST-2 · Sign in">
      <LoginForm />
    </AppSheet>
  );
}
