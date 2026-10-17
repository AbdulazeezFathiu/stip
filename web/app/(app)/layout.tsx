import type { Metadata } from "next";

/* The signed-in desk. Pages are static shells; their data loads in the browser from /api. */
export const metadata: Metadata = {
  robots: { index: false, follow: false },
};

export default function AppLayout({ children }: LayoutProps<"/">) {
  return children;
}
