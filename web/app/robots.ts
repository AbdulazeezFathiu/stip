import type { MetadataRoute } from "next";
import { config } from "@/lib/config";

export default function robots(): MetadataRoute.Robots {
  const base = config.siteUrl ?? "https://stiphq.com";
  return {
    rules: { userAgent: "*", allow: "/", disallow: ["/api/", "/admin", "/dashboard", "/library", "/settings"] },
    sitemap: `${base}/sitemap.xml`,
  };
}
