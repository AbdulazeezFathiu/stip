import path from "node:path";
import type { NextConfig } from "next";
import { endpointOrigin, missingRequired } from "./lib/config";

const isDev = process.env.NODE_ENV === "development";

/* The Content Security Policy from site/vercel.json, as strict as before. Fonts are now
   self-hosted by next/font, so Google's two origins are gone. Additions, only where needed:
   'unsafe-eval' in development (React's dev tooling), and the intake endpoint's origin in
   connect-src when NEXT_PUBLIC_INTAKE_ENDPOINT is set (DEPLOY.md section 2, step 1). */
const endpoint = endpointOrigin();
const csp = [
  "default-src 'self'",
  "style-src 'self' 'unsafe-inline'",
  "font-src 'self'",
  `script-src 'self' 'unsafe-inline'${isDev ? " 'unsafe-eval'" : ""}`,
  "img-src 'self' data:",
  `connect-src 'self'${endpoint ? " " + endpoint : ""}`,
  "form-action 'self' mailto:",
  "base-uri 'self'",
  "frame-ancestors 'none'",
].join("; ");

if (!isDev) {
  const missing = missingRequired();
  if (missing.length) {
    console.warn(
      `\n[stip] Not configured: ${missing.join(", ")}. The pages will show "not configured" markers. See .env.example.\n`,
    );
  }
}

const nextConfig: NextConfig = {
  cacheComponents: true,
  partialPrefetching: true,
  poweredByHeader: false,
  /* web/ is its own app inside the kit repo; keep Turbopack rooted here. */
  turbopack: { root: path.resolve(__dirname) },
  async headers() {
    return [
      {
        source: "/(.*)",
        headers: [
          { key: "X-Content-Type-Options", value: "nosniff" },
          { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
          { key: "Permissions-Policy", value: "camera=(), microphone=(), geolocation=(), interest-cohort=()" },
          { key: "X-Frame-Options", value: "DENY" },
          { key: "Content-Security-Policy", value: csp },
        ],
      },
    ];
  },
  /* The product app talks to the shared backend host through this site's own origin: /api/* here is
     /stip/* there. Same origin keeps the session cookie first-party and the CSP connect-src at 'self'.
     STIP_API_ORIGIN is the host's origin, e.g. https://api.example.com (no trailing slash). */
  async rewrites() {
    const origin = (process.env.STIP_API_ORIGIN ?? "").trim().replace(/\/+$/, "");
    if (!/^https?:\/\//.test(origin)) return [];
    return [{ source: "/api/:path*", destination: `${origin}/stip/:path*` }];
  },
  /* The HTML site used cleanUrls; old links to the .html files keep working. */
  async redirects() {
    return [
      { source: "/index.html", destination: "/", permanent: true },
      { source: "/samples.html", destination: "/samples", permanent: true },
    ];
  },
};

export default nextConfig;
