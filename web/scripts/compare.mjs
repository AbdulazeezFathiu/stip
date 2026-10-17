// Visual parity and quality checks: the React pages against the original HTML site.
//
//   REF=http://localhost:3201 NEW=http://localhost:3200 OUT=/tmp/stip-shots node scripts/compare.mjs
//
// REF serves site/ (with the placeholders filled in with the same values as the React
// build), NEW is `next start`. For each page, at 390 and 1440 px, light and dark, it takes
// full-page screenshots of both, diffs them pixel by pixel, runs axe-core on the React page,
// checks for horizontal overflow and collects console errors (CSP violations included).
import { chromium } from "playwright";
import { AxeBuilder } from "@axe-core/playwright";
import pixelmatch from "pixelmatch";
import { PNG } from "pngjs";
import fs from "node:fs";
import path from "node:path";

const REF = process.env.REF ?? "http://localhost:3201";
const NEW = process.env.NEW ?? "http://localhost:3200";
const OUT = process.env.OUT ?? "./.shots";
const PAGES = [
  { name: "index", ref: "/index.html", next: "/" },
  { name: "samples", ref: "/samples.html", next: "/samples" },
];
const WIDTHS = (process.env.WIDTHS ?? "390,1440").split(",").map(Number);
const SCHEMES = ["light", "dark"];
fs.mkdirSync(OUT, { recursive: true });

const browser = await chromium.launch();
let failures = 0;

async function shoot(url, width, scheme, file, extra) {
  const ctx = await browser.newContext({ viewport: { width, height: 900 }, colorScheme: scheme, reducedMotion: "reduce" });
  const page = await ctx.newPage();
  const errors = [];
  page.on("console", (m) => m.type() === "error" && errors.push(m.text()));
  page.on("pageerror", (e) => errors.push(String(e)));
  await page.goto(url, { waitUntil: "networkidle" });
  await page.evaluate(() => document.fonts.ready);
  const fonts = await page.evaluate(() => [...document.fonts].filter((f) => f.status === "loaded").map((f) => f.family));
  await page.screenshot({ path: file, fullPage: true });
  const result = { errors, fonts };
  if (extra) Object.assign(result, await extra(page));
  await ctx.close();
  return result;
}

async function quality(page) {
  const overflow = await page.evaluate(() => {
    const w = document.documentElement.clientWidth;
    const wide = document.documentElement.scrollWidth > w;
    const past = [...document.querySelectorAll("body *")]
      .filter((el) => {
        const r = el.getBoundingClientRect();
        return r.width > 0 && r.right > w + 0.5 && getComputedStyle(el).position !== "absolute";
      })
      .slice(0, 5)
      .map((el) => el.tagName + "." + el.className);
    return { wide, past };
  });
  const axe = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "best-practice"]).analyze();
  return { overflow, violations: axe.violations.map((v) => `${v.id} (${v.nodes.length})`) };
}

const rows = [];
for (const p of PAGES) {
  for (const width of WIDTHS) {
    for (const scheme of SCHEMES) {
      const tag = `${p.name}-${width}-${scheme}`;
      const refFile = path.join(OUT, `${tag}-html.png`);
      const newFile = path.join(OUT, `${tag}-react.png`);
      const ref = await shoot(REF + p.ref, width, scheme, refFile);
      const nxt = await shoot(NEW + p.next, width, scheme, newFile, quality);
      const a = PNG.sync.read(fs.readFileSync(refFile));
      const b = PNG.sync.read(fs.readFileSync(newFile));
      const w = Math.min(a.width, b.width);
      const h = Math.min(a.height, b.height);
      const crop = (img) => {
        const o = new PNG({ width: w, height: h });
        PNG.bitblt(img, o, 0, 0, w, h, 0, 0);
        return o;
      };
      const diff = new PNG({ width: w, height: h });
      const n = pixelmatch(crop(a).data, crop(b).data, diff.data, w, h, { threshold: 0.1 });
      fs.writeFileSync(path.join(OUT, `${tag}-diff.png`), PNG.sync.write(diff));
      const pct = ((100 * n) / (w * h)).toFixed(3);
      const row = {
        tag,
        heights: `${a.height}/${b.height}`,
        diffPx: n,
        diffPct: pct,
        axe: nxt.violations.join(", ") || "none",
        overflow: nxt.overflow.wide || nxt.overflow.past.length ? JSON.stringify(nxt.overflow) : "none",
        consoleErrors: nxt.errors.length ? nxt.errors.join(" | ") : "none",
        refErrors: ref.errors.length,
        fonts: [...new Set(nxt.fonts)].join("+"),
      };
      if (a.height !== b.height || n > 0 || nxt.violations.length || row.overflow !== "none" || nxt.errors.length) failures++;
      rows.push(row);
      console.log(JSON.stringify(row));
    }
  }
}
await browser.close();
console.log(failures ? `\n${failures} render(s) differ or have issues` : "\nall renders match with no issues");
