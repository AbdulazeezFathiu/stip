/**
 * Drives the product app in a real browser against a running API (offline: stub model, .eml outbox).
 *
 *   BASE=http://127.0.0.1:3000 OUTBOX=../api/outbox node scripts/app-e2e.mjs
 *
 * Needs: the API running with STIP_EMAIL_BACKEND=file, STIP_EMAIL_OUTBOX_DIR=$OUTBOX,
 * STIP_ADMIN_EMAILS=$ADMIN and STIP_SITE_URL=$BASE; the site built with STIP_API_ORIGIN pointing at it.
 * Checks the flow, axe (WCAG 2 A/AA), horizontal overflow at 390 px and console errors, light and dark.
 * SHOTS=<dir> also saves screenshots.
 */
import { readdirSync, readFileSync, statSync } from "node:fs";
import { join } from "node:path";
import { chromium } from "playwright";
import AxeBuilder from "@axe-core/playwright";

const BASE = process.env.BASE ?? "http://127.0.0.1:3000";
const OUTBOX = process.env.OUTBOX ?? "../api/outbox";
const ADMIN = process.env.ADMIN ?? "subomi@example.com";
const USER = process.env.USER_EMAIL ?? `dana+${Date.now()}@appraisals.example`;
const SHOTS = process.env.SHOTS ?? "";

let failures = 0;
const check = (label, ok, detail = "") => {
  console.log(`  [${ok ? "PASS" : "FAIL"}] ${label}${detail ? ": " + detail : ""}`);
  if (!ok) failures++;
};

function latest(kind, to) {
  const files = readdirSync(OUTBOX)
    .filter((f) => f.endsWith(`-${kind}.eml`))
    .map((f) => join(OUTBOX, f))
    .filter((f) => !to || readFileSync(f, "utf8").includes(`To: ${to}`))
    .sort((a, b) => statSync(a).mtimeMs - statSync(b).mtimeMs);
  return files.length ? readFileSync(files.at(-1), "utf8") : "";
}

function decodeQP(s) {
  return s.replace(/=\r?\n/g, "").replace(/=([0-9A-F]{2})/g, (_, h) => String.fromCharCode(parseInt(h, 16)));
}

async function signIn(page, email) {
  await page.goto(`${BASE}/login`);
  await page.fill("#email", email);
  await page.click("button[type=submit]");
  await page.getByText("Check your email.").waitFor();
  const mail = decodeQP(latest("magic_link", email));
  const link = mail.match(/https?:\/\/[^\s"<>]+\/login\?token=[\w-]+/)?.[0];
  check(`sign-in link emailed to ${email}`, Boolean(link));
  await page.goto(link);
  await page.waitForURL(/\/(dashboard|admin)/);
}

async function audit(page, label) {
  const axe = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "best-practice"]).analyze();
  check(`axe ${label}`, axe.violations.length === 0, axe.violations.map((v) => `${v.id}(${v.nodes.length})`).join(" "));
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth + 1);
  check(`no horizontal overflow ${label}`, !overflow);
}

const SAMPLE = {
  request: `From: Sample Home Lending, via AMC portal
Loan: SAMPLE-4004   Subject: 66 Heron Point Dr, Sampleton, FL 34000

The borrower's agent has provided the following sales. Please consider these sales and comment.

A) 5108 Cedar Glen Ct   closed 04/2026
B) 221 Marsh Wren Ln    closed 11/2025
C) 39 Harbor View Dr    pending`,
  notes: "Considered all three. No change to comps or value. Pending sales are on page 8.",
};

const browser = await chromium.launch();
const consoleErrors = [];
for (const scheme of ["light", "dark"]) {
  console.log(`\n== ${scheme}`);
  for (const width of [390, 1440]) {
    const ctx = await browser.newContext({ viewport: { width, height: 900 }, colorScheme: scheme });
    const page = await ctx.newPage();
    page.on("console", (m) => m.type() === "error" && consoleErrors.push(`${page.url()}: ${m.text()}`));
    const who = `${USER.replace("@", `-${scheme}${width}@`)}`;
    console.log(`-- ${width}px as ${who}`);

    await page.goto(`${BASE}/login`);
    await audit(page, `/login ${scheme} ${width}`);
    if (SHOTS) await page.screenshot({ path: `${SHOTS}/login-${scheme}-${width}.png`, fullPage: true });

    await signIn(page, who);
    check("lands on the desk", page.url().includes("/dashboard"));
    await page.getByText(/@in\./).first().waitFor();
    await audit(page, `/dashboard ${scheme} ${width}`);
    if (SHOTS) await page.screenshot({ path: `${SHOTS}/dashboard-${scheme}-${width}.png`, fullPage: true });

    await page.fill("#request", SAMPLE.request);
    await page.fill("#notes", SAMPLE.notes);
    await page.click("text=Send for drafting");
    const notice = page.locator("[role=status]").filter({ hasText: "ST-" });
    await notice.waitFor();
    const text = await notice.innerText();
    const ref = text.match(/ST-\d+/)[0];
    check("request accepted", /is in\. Your draft is due back by/.test(text), ref);
    check("says what was removed", text.includes("1 subject address and 1 loan or file number"));

    await page.goto(`${BASE}/dashboard/request?ref=${ref}`);
    await page.getByText("What was removed before drafting.").waitFor();
    check("removed table shows the original", await page.getByText("66 Heron Point Dr, Sampleton, FL 34000").first().isVisible());
    check("no draft before review", !(await page.getByText("Your drafted reply.").isVisible()));
    await audit(page, `/dashboard/request ${scheme} ${width}`);

    // Admin: queue, cutoff, review, the value check, approve.
    const admin = await (await browser.newContext({ viewport: { width, height: 900 }, colorScheme: scheme })).newPage();
    admin.on("console", (m) => m.type() === "error" && consoleErrors.push(`${admin.url()}: ${m.text()}`));
    await signIn(admin, ADMIN);
    check("admin lands on the queue", admin.url().includes("/admin"));
    await admin.getByRole("link", { name: ref }).waitFor();
    check("cutoff indicator shown", await admin.getByText(/cutoff|Not a business day/i).first().isVisible());
    await audit(admin, `/admin ${scheme} ${width}`);
    if (SHOTS) await admin.screenshot({ path: `${SHOTS}/admin-${scheme}-${width}.png`, fullPage: true });

    await admin.goto(`${BASE}/admin/request?ref=${ref}`);
    await admin.getByText("Value check passed.").waitFor();
    // Make the draft talk about changing the value: the check must block it.
    await admin.fill("#closing", "Based on the agent's sales, the opinion of value was increased to $455,000.");
    await admin.click("text=Save edits and re-check >> nth=0");
    await admin.getByText("Blocked by the value check").waitFor();
    check("value-change edit is blocked", true);
    check("approve disabled while blocked", await admin.getByRole("button", { name: "Approve and send" }).isDisabled());
    await audit(admin, `/admin/request blocked ${scheme} ${width}`);
    if (SHOTS) await admin.screenshot({ path: `${SHOTS}/review-blocked-${scheme}-${width}.png`, fullPage: true });
    await admin.fill("#closing", "After considering these sales, the comparables selected and the opinion of value for [subject] were not changed.");
    await admin.click("text=Save edits and re-check >> nth=0");
    await admin.getByText("Value check passed.").waitFor();
    await admin.click("text=Approve and send");
    await admin.getByText(/Approved\. The draft was emailed/).waitFor();
    const mail = decodeQP(latest("draft", who));
    check("draft emailed with identifiers restored", mail.includes("value for 66 Heron Point Dr, Sampleton, FL 34000 were not changed") && !mail.includes("[subject]") && !mail.includes("[loan]"));
    check("no value figure in the email", !mail.includes("455,000"));
    await admin.context().close();

    await page.goto(`${BASE}/dashboard/request?ref=${ref}`);
    await page.getByText("Your drafted reply.").waitFor();
    check("appraiser sees the sent reply with the hatched value row", await page.getByText(/Appraiser only\. Not read/).first().isVisible());
    await page.click("text=Save reply to library");
    await page.getByText("Saved to your library.").waitFor();
    await audit(page, `/dashboard/request sent ${scheme} ${width}`);
    if (SHOTS) await page.screenshot({ path: `${SHOTS}/request-${scheme}-${width}.png`, fullPage: true });
    await page.goto(`${BASE}/library`);
    await page.getByText(`Reply ${ref}`).waitFor();
    check("library holds the saved reply", true);
    await audit(page, `/library ${scheme} ${width}`);
    await page.goto(`${BASE}/settings`);
    await page.locator("#standing").waitFor();
    await audit(page, `/settings ${scheme} ${width}`);
    await ctx.close();
  }
}
check("no console errors", consoleErrors.length === 0, consoleErrors.slice(0, 3).join(" | "));
await browser.close();
console.log(failures ? `\n${failures} CHECK(S) FAILED` : "\nALL CHECKS PASSED");
process.exit(failures ? 1 : 0);
