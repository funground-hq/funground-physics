// FP-70, FP-71: check the built static site (tools/build_site.py) as GitHub Pages will serve it: plain files from
// a plain server (no COOP/COEP headers, no zip route), under a sub-path like /funground-physics/.
//   node tools/check_site.mjs [--site _site] [--seconds 2]
// 1. the landing page links to the demo; the demo runs and its picture changes
// 2. web/phone_test.html?auto at a phone's viewport fills in every row, with no errors, and builds the issue link
// 3. no request leaves the site, and none fails
import fs from "node:fs";
import http from "node:http";
import path from "node:path";
import { ROOT, argument, startBrowser } from "./web_check.mjs";

const site = path.resolve(argument("--site", path.join(ROOT, "_site")));
const seconds = Number(argument("--seconds", 2));
const BASE = "/funground-physics/";
const TYPES = { ".html": "text/html", ".js": "text/javascript", ".mjs": "text/javascript", ".json": "application/json",
                ".wasm": "application/wasm", ".zip": "application/zip", ".whl": "application/zip", ".py": "text/plain",
                ".md": "text/markdown" };
const server = http.createServer((req, res) => {
  const clean = decodeURIComponent(new URL(req.url, "http://x").pathname);
  let file = clean.startsWith(BASE) ? path.join(site, clean.slice(BASE.length)) : null;
  if (file && fs.existsSync(file) && fs.statSync(file).isDirectory()) file = path.join(file, "index.html");
  if (!file || !file.startsWith(site) || !fs.existsSync(file)) { res.writeHead(404); res.end(); return; }
  res.writeHead(200, { "Content-Type": TYPES[path.extname(file)] ?? "application/octet-stream" });
  fs.createReadStream(file).pipe(res);
});
await new Promise((done) => server.listen(0, "127.0.0.1", done));
const origin = `http://127.0.0.1:${server.address().port}`;
const browser = await startBrowser();
const problems = [], result = {};

function watch(page) {
  page.on("pageerror", (e) => problems.push(`page error: ${e}`));
  page.on("console", (m) => { if (m.type() === "error") problems.push(`console: ${m.text()}`); });
  page.on("requestfinished", async (r) => {
    if (!r.url().startsWith(origin)) problems.push(`left the site: ${r.url()}`);
    const response = await r.response();
    if (response && response.status() >= 400) problems.push(`${response.status()}: ${r.url()}`);
  });
  page.on("requestfailed", (r) => { if (!r.url().startsWith("about:")) problems.push(`failed: ${r.url()}`); });
}

let ok = false;
try {
  const page = await browser.newPage({ viewport: { width: 800, height: 500 } });
  watch(page);
  await page.goto(origin + BASE);
  await page.click("text=The demo");
  await page.waitForURL(/web\/demo\.html$/);                   // the landing page's link works...
  // ...then read pictures with ?check=1, which keeps WebGL's picture between frames. Without it a picture read
  // back may be blank, and a blank against a drawn one looks like "every pixel changed" (Sprint 10).
  await page.goto(page.url() + "?check=1");
  await page.waitForFunction(() => window.demo?.error || (window.demo?.ready && window.demo.frames > 5), null,
                             { timeout: 120000 });
  const before = await page.evaluate(() => window.demo.snapshot());
  await page.waitForTimeout(2000);
  const after = await page.evaluate(() => window.demo.snapshot());
  let changed = 0;
  let blank = 0;
  for (let i = 0; i < before.length; i += 4) {
    if (Math.abs(before[i] - after[i]) + Math.abs(before[i + 1] - after[i + 1]) + Math.abs(before[i + 2] - after[i + 2]) > 30) changed++;
    if (after[i + 3] === 0) blank++;
  }
  if (blank > before.length / 8) problems.push(`the demo's picture is ${blank} transparent pixels: nothing drawn?`);
  result.demo = { error: await page.evaluate(() => window.demo.error), pixels_changed: changed,
                  first_frame_ms: await page.evaluate(() => window.demo.firstFrameMs) };
  await page.close();

  const context = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2,
                                             isMobile: true, hasTouch: true });
  const phone = await context.newPage();
  watch(phone);
  await phone.goto(`${origin}${BASE}web/phone_test.html?auto&seconds=${seconds}`);
  await phone.waitForFunction(() => window.phoneTest.done, null, { timeout: 600000 });
  const test = await phone.evaluate(() => window.phoneTest);
  result.phone_test = test.results;
  result.issue_link_carries_results = test.issueURL.startsWith("https://github.com/funground-hq/funground-physics/issues/new?")
    && decodeURIComponent(test.issueURL.replace(/\+/g, " ")).includes("| 30 |");
  const shot = argument("--screenshot");
  if (shot) await phone.screenshot({ path: shot, fullPage: true });

  console.log(JSON.stringify(result, null, 1));
  if (problems.length) console.log("problems:", problems);
  ok = problems.length === 0 && !result.demo.error && result.demo.pixels_changed > 40
    && result.demo.pixels_changed < before.length / 4 * 0.9                  // not "everything": a blank picture
    && test.results.length === 3 && test.results.every((r) => !r.error && r.fps > 0 && r.median_ms > 0)
    && result.issue_link_carries_results;
} finally {
  await browser.close();
  server.close();
}
console.log(ok ? "site check: passed" : "site check: FAILED");
process.exit(ok ? 0 : 1);
