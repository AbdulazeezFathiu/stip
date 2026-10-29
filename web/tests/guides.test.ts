import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { describe, expect, it } from "vitest";
import { formatDate, getGuide, GUIDES_DIR, listGuides, parseFrontMatter, parseGuide, renderGuide } from "../lib/guides";

const BODY = "A guide body long enough to publish. ".repeat(10);
const file = (fm: string, body = BODY) => `---\n${fm}\n---\n\n${body}`;
const GOOD = 'title: "A title that is long enough"\ndescription: "A description that is comfortably longer than fifty characters."\ndate: 2026-10-24';

/* The Stip pack's critic.forbidden_phrases (engine/packs/stip/PACK.md front matter). */
const FORBIDDEN = [
  "guarantee",
  "100%",
  "risk-free",
  "USPAP compliant",
  "USPAP-compliant",
  "AI appraisal",
  "support your value",
  "defend your value",
  "hit the value",
  "approved by",
];

describe("guide files", () => {
  it("parses front matter, quoted or not", () => {
    const { data, body } = parseFrontMatter('---\ntitle: "Say \\"hi\\""\ndate: 2026-10-24\n---\nBody');
    expect(data).toEqual({ title: 'Say "hi"', date: "2026-10-24" });
    expect(body).toBe("Body");
  });
  it("checks the fields and drops a leading h1 that repeats the title", () => {
    const g = parseGuide("a-guide", file(GOOD, "# A title that is long enough\n\n" + BODY));
    expect(g.updated).toBe("2026-10-24");
    expect(g.markdown.startsWith("A guide body")).toBe(true);
    expect(() => parseGuide("Bad_Slug", file(GOOD))).toThrow(/file name/);
    expect(() => parseGuide("a", file(GOOD.replace("2026-10-24", "24 Oct"))) ).toThrow(/date/);
    expect(() => parseGuide("a", file(GOOD.replace(/description: .*/, 'description: "short"')))).toThrow(/description/);
    expect(() => parseGuide("a", file(GOOD, "Too short."))).toThrow(/too short/);
  });
  it("lists newest first, skips _drafts and returns null for unknown slugs", () => {
    const dir = fs.mkdtempSync(path.join(os.tmpdir(), "guides-"));
    fs.writeFileSync(path.join(dir, "older-one.md"), file(GOOD.replace("2026-10-24", "2026-10-01")));
    fs.writeFileSync(path.join(dir, "newer-one.md"), file(GOOD));
    fs.writeFileSync(path.join(dir, "_draft.md"), "not a guide");
    expect(listGuides(dir).map((g) => g.slug)).toEqual(["newer-one", "older-one"]);
    expect(getGuide("older-one", dir)?.date).toBe("2026-10-01");
    expect(getGuide("missing", dir)).toBeNull();
    expect(getGuide("../etc/passwd", dir)).toBeNull();
    expect(listGuides(path.join(dir, "nope"))).toEqual([]);
  });
  it("renders Markdown and escapes raw HTML", () => {
    const html = renderGuide("## Head\n\n**bold** [link](/samples)\n\n<script>alert(1)</script>\n");
    expect(html).toContain("<h2>Head</h2>");
    expect(html).toContain('<a href="/samples">link</a>');
    expect(html).not.toContain("<script>");
    expect(html).toContain("&lt;script&gt;");
  });
  it("formats dates in US style without shifting the day", () => {
    expect(formatDate("2026-10-24")).toBe("October 24, 2026");
  });
});

describe("published guides (content/guides)", () => {
  const guides = listGuides(GUIDES_DIR);
  it("has the approved UAD 3.6 guide", () => {
    expect(guides.map((g) => g.slug)).toContain("uad-3-6-common-errors-revision-requests");
  });
  it("the UAD 3.6 guide closes with the free first draft, linked to the form", () => {
    const g = getGuide("uad-3-6-common-errors-revision-requests")!;
    const about = g.markdown.slice(g.markdown.indexOf("## About Stip"), g.markdown.indexOf("## Sources"));
    expect(about).toContain("[Your first draft is free: no card, no signup.](/#draft)");
    expect(about).not.toMatch(/opens in/i);
    expect(g.updated).toBe("2026-10-26");
  });
  for (const meta of guides) {
    const g = getGuide(meta.slug)!;
    const text = `${g.title}\n${g.description}\n${g.markdown}`;
    it(`${g.slug}: follows the pack's rules`, () => {
      for (const p of FORBIDDEN) expect(text.toLowerCase()).not.toContain(p.toLowerCase());
      expect(text).not.toMatch(/[—–]/); // no em or en dashes
      expect(text).not.toMatch(/<[a-z!/]/i); // Markdown only
    });
    it(`${g.slug}: links only to the free-draft form, samples, guides or terms (Stip is open)`, () => {
      expect(text).not.toMatch(/buy\.stripe\.com|\]\(\/\)|\/login|opens in early November/i);
      for (const [, href] of text.matchAll(/\]\(([^)]+)\)/g)) {
        expect(href, href).toMatch(/^(https:\/\/|\/#draft$|\/(samples|guides|terms)\b)/);
      }
    });
  }
});

describe("guides synced from the agency hub", () => {
  it("reads both folders and a committed file wins over a synced one", () => {
    const a = fs.mkdtempSync(path.join(os.tmpdir(), "guides-a-"));
    const b = fs.mkdtempSync(path.join(os.tmpdir(), "guides-b-"));
    fs.writeFileSync(path.join(a, "same-slug.md"), file(GOOD.replace("2026-10-24", "2026-10-02")));
    fs.writeFileSync(path.join(b, "same-slug.md"), file(GOOD.replace("2026-10-24", "2026-10-03")));
    fs.writeFileSync(path.join(b, "hub-only.md"), file(GOOD));
    expect(listGuides([a, b]).map((g) => g.slug)).toEqual(["hub-only", "same-slug"]);
    expect(getGuide("same-slug", [a, b])?.date).toBe("2026-10-02");
    expect(getGuide("hub-only", [a, b])?.date).toBe("2026-10-24");
  });
  it("turns a published hub item into a valid guide file, or says why not", async () => {
    const { guideFile } = await import("../scripts/sync-guides.mjs");
    const item = {
      slug: "a-hub-guide",
      title: 'A "quoted" title long enough',
      description: "A description that is comfortably longer than fifty characters, from the hub.",
      published_at: "2026-10-28T16:01:32Z",
      updated_at: "2026-10-29T09:00:00Z",
      body_markdown: "# A title\n\n" + BODY,
    };
    const f = guideFile(item);
    expect(f.error).toBeUndefined();
    const g = parseGuide("a-hub-guide", f.text ?? "");
    expect(g.title).toBe('A "quoted" title long enough');
    expect(g.date).toBe("2026-10-28");
    expect(g.updated).toBe("2026-10-29");
    expect(guideFile({ ...item, body_markdown: "short" }).error).toMatch(/short/);
    expect(guideFile({ ...item, body_markdown: BODY + " Stip opens in early November." }).error).toMatch(/opening/);
    expect(guideFile({ ...item, slug: "Bad Slug" }).error).toMatch(/slug/);
  });
});
