// Drives the free-draft form on the original HTML page and on the React page through the
// same steps and prints what a visitor would see at each step, side by side. Any field
// that differs is reported.
//
//   REF=http://localhost:3201/index.html NEW=http://localhost:3200/ node scripts/intake-e2e.mjs
//   ENDPOINT=1 ...   (both pages built/filled with an https intake endpoint; the POST is intercepted)
import { chromium } from "playwright";

const REF = process.env.REF ?? "http://localhost:3201/index.html";
const NEW = process.env.NEW ?? "http://localhost:3200/";
const ENDPOINT = process.env.ENDPOINT === "1";
const FAIL = process.env.FAIL === "1";

const ADDR_TEXT = "Loan: 123456789   Subject: 4512 Willow Creek Dr, Plano, TX\n1. Comparable 2 is 1.38 miles away.";

async function state(page) {
  return page.evaluate(() => {
    const vis = (id) => {
      const el = document.getElementById(id);
      return el && !el.hidden && getComputedStyle(el).display !== "none" ? el.textContent.replace(/\s+/g, " ").trim() : null;
    };
    const after = document.getElementById("after");
    return {
      focus: document.activeElement?.id || document.activeElement?.tagName,
      eRequest: vis("e-request"),
      eEmail: vis("e-email"),
      eRedacted: vis("e-redacted"),
      notice: vis("id-check"),
      invalid: ["f-request", "f-email", "f-redacted"].map((id) => document.getElementById(id).getAttribute("aria-invalid")).join(","),
      afterHeading: after.hidden ? null : after.querySelector("h3").textContent,
      afterMsg: vis("after-msg"),
      composed: document.getElementById("f-composed").value,
      copyStatus: document.getElementById("copy-status").textContent,
    };
  });
}

async function run(url) {
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ permissions: ["clipboard-read", "clipboard-write"] });
  const page = await ctx.newPage();
  const log = [];
  const posts = [];
  const consoleErrors = [];
  page.on("console", (m) => m.type() === "error" && consoleErrors.push(m.text().replace(/\s+/g, " ")));
  await page.route("https://intake.example.com/**", async (route) => {
    posts.push(route.request().postData());
    await route.fulfill({ status: FAIL ? 500 : 200, body: "{}", headers: { "access-control-allow-origin": "*" } });
  });
  await page.goto(url, { waitUntil: "networkidle" });
  const submit = () => page.click('#intake button[type="submit"]');

  await submit();
  log.push(["empty submit", await state(page)]);

  await page.fill("#f-request", ADDR_TEXT);
  await page.waitForTimeout(700);
  log.push(["identifier notice", await state(page)]);

  await page.fill("#f-email", "not-an-email");
  await submit();
  log.push(["bad email, unticked", await state(page)]);

  await page.fill("#f-email", "me@example.com");
  await submit();
  log.push(["unticked box", await state(page)]);

  await page.check("#f-redacted");
  await page.fill("#f-notes", "comp 2 is the only greenbelt sale, see p9. No change.");
  await page.fill("#f-due", "Tue 2 pm Pacific");
  await page.check('input[name=form][value="UAD 3.6"]');
  await submit();
  await page.waitForTimeout(400);
  log.push(["valid submit", await state(page)]);

  await page.click("#copy");
  await page.waitForTimeout(200);
  log.push(["copy button", { ...(await state(page)), clipboard: await page.evaluate(() => navigator.clipboard.readText()) }]);

  if (!ENDPOINT) {
    await page.evaluate(() => navigator.clipboard.writeText(""));
    await page.fill("#f-request", "1. " + "Please comment on the market conditions adjustment. ".repeat(40));
    await submit();
    await page.waitForTimeout(400);
    const s = await state(page);
    log.push(["long request", { ...s, composed: s.composed.length, clipboardLength: (await page.evaluate(() => navigator.clipboard.readText())).length }]);
  }
  await browser.close();
  return { log, posts, consoleErrors };
}

const a = await run(REF);
const b = await run(NEW);
let diffs = 0;
a.log.forEach(([step, sa], i) => {
  const sb = b.log[i][1];
  for (const k of Object.keys({ ...sa, ...sb })) {
    const same = JSON.stringify(sa[k]) === JSON.stringify(sb[k]);
    if (!same) diffs++;
    console.log(`${same ? "  same" : "DIFFER"}  ${step.padEnd(20)} ${k.padEnd(14)} ${JSON.stringify(sb[k])?.slice(0, 150)}${same ? "" : "\n        html was " + JSON.stringify(sa[k])?.slice(0, 150)}`);
  }
});
console.log("\nPOST bodies html:", JSON.stringify(a.posts));
console.log("POST bodies react:", JSON.stringify(b.posts));
if (JSON.stringify(a.posts) !== JSON.stringify(b.posts)) diffs++;
console.log("console errors html:", JSON.stringify(a.consoleErrors));
console.log("console errors react:", JSON.stringify(b.consoleErrors));
console.log(diffs ? `\n${diffs} difference(s)` : "\nidentical behaviour");
