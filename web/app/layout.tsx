import type { Metadata, Viewport } from "next";
import { Archivo, IBM_Plex_Mono } from "next/font/google";
import { config } from "@/lib/config";
import "./globals.css";

/* DESIGN.md 3.2: Archivo (width axis 62 to 125, weights 400 to 800) and IBM Plex Mono 400/500,
   self-hosted by next/font, with the spec's fallback stacks. */
const archivo = Archivo({
  subsets: ["latin"],
  axes: ["wdth"],
  display: "swap",
  variable: "--font-archivo",
  fallback: ["Helvetica Neue", "Helvetica", "Arial", "sans-serif"],
});
const plex = IBM_Plex_Mono({
  subsets: ["latin"],
  weight: ["400", "500"],
  display: "swap",
  variable: "--font-plex",
  fallback: ["ui-monospace", "Menlo", "Consolas", "Courier New", "monospace"],
});

/* Pages are static; this keeps them that way. */
export const ensureStatic = "navigation";

export const metadata: Metadata = {
  metadataBase: config.siteUrl ? new URL(config.siteUrl) : undefined,
  title: "Stip: revision request replies for appraisers",
  description:
    "Send an AMC or lender revision request with a few notes and get a drafted reply the same business day, in your words. Stip never touches your value. First draft free, then $29 a month.",
  openGraph: {
    title: "Stip: revision request replies for appraisers",
    description:
      "Send a revision request, get a drafted reply the same business day. It never touches your value. First draft free.",
    type: "website",
    url: config.siteUrl ? "/" : undefined,
  },
};

export const viewport: Viewport = {
  colorScheme: "light dark",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en" data-scroll-behavior="smooth" className={`${archivo.variable} ${plex.variable}`}>
      <body>{children}</body>
    </html>
  );
}
