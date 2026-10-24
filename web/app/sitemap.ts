import type { MetadataRoute } from "next";
import { config } from "@/lib/config";
import { listGuides } from "@/lib/guides";

/* The public pages and every guide. The signed-in app (/login, /dashboard, /admin ...) is left out. */
export default function sitemap(): MetadataRoute.Sitemap {
  const base = config.siteUrl ?? "https://stiphq.com";
  const guides = listGuides();
  return [
    { url: `${base}/`, changeFrequency: "weekly", priority: 1 },
    { url: `${base}/samples`, changeFrequency: "monthly", priority: 0.7 },
    {
      url: `${base}/guides`,
      lastModified: guides[0]?.updated,
      changeFrequency: "weekly",
      priority: 0.8,
    },
    ...guides.map((g) => ({
      url: `${base}/guides/${g.slug}`,
      lastModified: g.updated,
      changeFrequency: "monthly" as const,
      priority: 0.7,
    })),
    { url: `${base}/terms`, changeFrequency: "yearly", priority: 0.3 },
  ];
}
