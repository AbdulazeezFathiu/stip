/**
 * Guides: approved articles from the agency's content role, published as Markdown files in content/guides/.
 *
 * Each file is <slug>.md with front matter between --- lines:
 *   title:        one line, 10 to 120 characters
 *   description:  one line, 50 to 300 characters (the meta description and the index blurb)
 *   date:         YYYY-MM-DD, the day it went live on the site
 *   updated:      optional YYYY-MM-DD, the last real change
 * Other keys (hub_item, hub_version: where it came from in the hub) are kept but not shown.
 *
 * Files are read at build time; a file that breaks these rules fails the build instead of shipping a bad page.
 * How a guide gets here: engine/packs/stip/PACK.md, "Guides on stiphq.com".
 */
import fs from "node:fs";
import path from "node:path";
import { Marked } from "marked";

export const GUIDES_DIR = path.join(process.cwd(), "content", "guides");

const SLUG = /^[a-z0-9]+(?:-[a-z0-9]+)*$/;
const DATE = /^\d{4}-\d{2}-\d{2}$/;

export type GuideMeta = {
  slug: string;
  title: string;
  description: string;
  /** YYYY-MM-DD */
  date: string;
  /** YYYY-MM-DD; equals date when the file has no `updated`. */
  updated: string;
};
export type Guide = GuideMeta & { markdown: string };

/** Split "---\nkey: value\n---\nbody" into its fields and body. Values may be wrapped in double quotes. */
export function parseFrontMatter(raw: string): { data: Record<string, string>; body: string } {
  const text = raw.replace(/^﻿/, "").replace(/\r\n/g, "\n");
  const m = /^---\n([\s\S]*?)\n---\n?/.exec(text);
  if (!m) return { data: {}, body: text };
  const data: Record<string, string> = {};
  for (const line of m[1].split("\n")) {
    const kv = /^([A-Za-z_][\w-]*):\s*(.*)$/.exec(line);
    if (!kv) continue;
    let v = kv[2].trim();
    if (v.length >= 2 && v.startsWith('"') && v.endsWith('"')) {
      v = v.slice(1, -1).replace(/\\"/g, '"').replace(/\\\\/g, "\\");
    }
    data[kv[1]] = v;
  }
  return { data, body: text.slice(m[0].length) };
}

/** Parse and check one guide file. Throws with the file name and the rule it broke. */
export function parseGuide(slug: string, raw: string): Guide {
  const where = `content/guides/${slug}.md`;
  if (!SLUG.test(slug)) throw new Error(`${where}: the file name must be lowercase words joined by hyphens`);
  const { data, body } = parseFrontMatter(raw);
  const title = (data.title ?? "").trim();
  const description = (data.description ?? "").trim();
  const date = (data.date ?? "").trim();
  const updated = (data.updated ?? "").trim() || date;
  if (title.length < 10 || title.length > 120) throw new Error(`${where}: title must be 10 to 120 characters`);
  if (description.length < 50 || description.length > 300)
    throw new Error(`${where}: description must be 50 to 300 characters`);
  for (const [k, v] of [
    ["date", date],
    ["updated", updated],
  ] as const) {
    if (!DATE.test(v) || Number.isNaN(Date.parse(v))) throw new Error(`${where}: ${k} must be YYYY-MM-DD`);
  }
  // The page prints the title as its h1, so a leading "# Title" line in the body would repeat it.
  const markdown = body.replace(/^\s*# [^\n]*\n+/, "").trim() + "\n";
  if (markdown.trim().length < 200) throw new Error(`${where}: the body is too short to publish`);
  return { slug, title, description, date, updated, markdown };
}

function slugs(dir: string): string[] {
  try {
    return fs
      .readdirSync(dir)
      .filter((f) => f.endsWith(".md") && !f.startsWith("_"))
      .map((f) => f.slice(0, -3));
  } catch {
    return [];
  }
}

/** Every guide, newest first. */
export function listGuides(dir: string = GUIDES_DIR): GuideMeta[] {
  return slugs(dir)
    .map((slug) => {
      const { markdown: _markdown, ...meta } = parseGuide(slug, fs.readFileSync(path.join(dir, `${slug}.md`), "utf8"));
      void _markdown;
      return meta;
    })
    .sort((a, b) => b.date.localeCompare(a.date) || a.title.localeCompare(b.title));
}

/** One guide, or null when there is no such file. */
export function getGuide(slug: string, dir: string = GUIDES_DIR): Guide | null {
  if (!SLUG.test(slug) || !slugs(dir).includes(slug)) return null;
  return parseGuide(slug, fs.readFileSync(path.join(dir, `${slug}.md`), "utf8"));
}

const escapeHtml = (t: string) => t.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");

/* Raw HTML in a guide is shown as text, never rendered: guides are Markdown only, like the hub's content rules. */
const md = new Marked({
  gfm: true,
  renderer: {
    html({ text }) {
      return escapeHtml(text);
    },
  },
});

/** Markdown to HTML, for a reviewed guide file in this repo. */
export function renderGuide(markdown: string): string {
  return md.parse(markdown, { async: false });
}

/** "October 24, 2026" from "2026-10-24", without the build machine's time zone shifting the day. */
export function formatDate(iso: string): string {
  const [y, m, d] = iso.split("-").map(Number);
  return new Date(Date.UTC(y, m - 1, d)).toLocaleDateString("en-US", {
    year: "numeric",
    month: "long",
    day: "numeric",
    timeZone: "UTC",
  });
}
