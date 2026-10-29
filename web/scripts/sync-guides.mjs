#!/usr/bin/env node
/**
 * Build step (npm "prebuild"): copy every guide the agency has published from the hub's public content API into
 * content/guides-hub/ (gitignored), so a guide the agency reviews and publishes goes live on the next build without
 * anyone committing it. The hub starts that build itself through the Vercel deploy hook on every publish or retire.
 *
 * Never fails the build: if the hub is down or a guide breaks the site's rules (lib/guides.ts parseGuide), it is
 * skipped with a warning and the committed guides in content/guides/ still ship. A committed file with the same
 * slug wins (lib/guides.ts reads content/guides/ first).
 *
 * CONTENT_API_ORIGIN overrides the hub origin; GUIDES_SYNC=0 turns the step off.
 */
import fs from "node:fs";
import path from "node:path";

const ORIGIN = (process.env.CONTENT_API_ORIGIN || "https://hub-0g31.onrender.com").replace(/\/+$/, "");
const BASE = `${ORIGIN}/seller/public/content/stip`;
const OUT = path.join(process.cwd(), "content", "guides-hub");
const COMMITTED = path.join(process.cwd(), "content", "guides");
const SLUG = /^[a-z0-9]+(?:-[a-z0-9]+)*$/;
const OPENING_SOON = /opens in early november/i;

async function get(url) {
  const ctl = new AbortController();
  const t = setTimeout(() => ctl.abort(), 15000);
  try {
    const r = await fetch(url, { signal: ctl.signal, headers: { accept: "application/json" } });
    if (!r.ok) throw new Error(`HTTP ${r.status}`);
    return await r.json();
  } finally {
    clearTimeout(t);
  }
}

const day = (iso) => (typeof iso === "string" && /^\d{4}-\d{2}-\d{2}/.test(iso) ? iso.slice(0, 10) : null);
const q = (v) => JSON.stringify(String(v)); // parseFrontMatter unquotes "..." with \" and \\

/** The text of a guide file, or the reason it can't be one. */
export function guideFile(item) {
  const slug = String(item.slug || "");
  const title = String(item.title || "").trim();
  const description = String(item.description || "").trim();
  const date = day(item.published_at) || day(item.updated_at);
  const updated = day(item.updated_at) || date;
  const body = String(item.body_markdown || "").replace(/^\s*# [^\n]*\n+/, "").trim();
  if (!SLUG.test(slug)) return { error: "bad slug" };
  if (title.length < 10 || title.length > 120 || /\n/.test(title)) return { error: "title length" };
  if (description.length < 50 || description.length > 300 || /\n/.test(description)) return { error: "description length" };
  if (!date) return { error: "no date" };
  if (body.length < 200) return { error: "body too short" };
  if (OPENING_SOON.test(body)) return { error: "opening-soon line" };
  const fm = [`title: ${q(title)}`, `description: ${q(description)}`, `date: ${date}`];
  if (updated && updated !== date) fm.push(`updated: ${updated}`);
  fm.push(`hub_slug: ${slug}`);
  return { text: `---\n${fm.join("\n")}\n---\n\n${body}\n` };
}

async function main() {
  if (process.env.GUIDES_SYNC === "0") return console.log("sync-guides: off (GUIDES_SYNC=0)");
  fs.rmSync(OUT, { recursive: true, force: true });
  fs.mkdirSync(OUT, { recursive: true });
  let list;
  try {
    list = await get(BASE);
  } catch (e) {
    return console.warn(`sync-guides: hub unreachable (${e.message}); building with committed guides only`);
  }
  const committed = new Set(
    fs.existsSync(COMMITTED) ? fs.readdirSync(COMMITTED).filter((f) => f.endsWith(".md")).map((f) => f.slice(0, -3)) : [],
  );
  let wrote = 0;
  for (const meta of list.items || []) {
    if (!SLUG.test(String(meta.slug || "")) || committed.has(meta.slug)) continue;
    try {
      const item = await get(`${BASE}/${meta.slug}`);
      const f = guideFile(item);
      if (f.error) {
        console.warn(`sync-guides: skipped ${meta.slug}: ${f.error}`);
        continue;
      }
      fs.writeFileSync(path.join(OUT, `${meta.slug}.md`), f.text);
      wrote++;
    } catch (e) {
      console.warn(`sync-guides: skipped ${meta.slug}: ${e.message}`);
    }
  }
  console.log(`sync-guides: ${wrote} guide(s) from the hub, ${committed.size} committed`);
}

if (import.meta.url === `file://${process.argv[1]}`) await main();
