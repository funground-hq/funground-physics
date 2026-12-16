// FP-76: how a large mesh reaches the page, base64 text against transferred buffers (FP-ADR-0031).
// Opens web/demo.html?sketch=big_mesh_world.py (about 100,000 triangles) both ways, `--runs` times each, and reports
// the tick that brought the mesh: the worker's time to make the messages, the round trip, and the page's time.
//   PYODIDE_DIR=... MUJOCO_WHEEL=... node tools/check_binary_meshes.mjs [--runs 3] [--triangles 100000]
import path from "node:path";
import { argument, startBrowser, startServer } from "./web_check.mjs";

const pyodideDir = process.env.PYODIDE_DIR, wheel = process.env.MUJOCO_WHEEL;
if (!pyodideDir || !wheel) { console.error("set PYODIDE_DIR and MUJOCO_WHEEL"); process.exit(2); }
const runs = Number(argument("--runs", 3)), triangles = Number(argument("--triangles", 100000));
const server = await startServer([`/pyodide/=${pyodideDir}`, `/wheels/=${path.dirname(path.resolve(wheel))}`]);
const browser = await startBrowser();
const median = (xs) => [...xs].sort((a, b) => a - b)[Math.floor(xs.length / 2)];
const results = {}, errors = [];
let ok = true;
try {
  for (const binary of ["1", "0"]) {
    const ticks = [];
    for (let run = 0; run < runs; run++) {
      const page = await browser.newPage({ viewport: { width: 800, height: 500 } });
      page.on("pageerror", (e) => errors.push(String(e)));
      await page.goto(`${server.url}web/demo.html?sketch=big_mesh_world.py&triangles=${triangles}&binary=${binary}` +
                      `&wheel=/wheels/${path.basename(wheel)}`);
      await page.waitForFunction(() => window.demo.error || (window.demo.ready && window.demo.frames > 10), null,
                                 { timeout: 300000 });
      const demo = await page.evaluate(() => ({ error: window.demo.error, meshTicks: window.demo.meshTicks }));
      if (demo.error) { errors.push(demo.error); ok = false; }
      ticks.push(demo.meshTicks[0]);
      await page.close();
    }
    const pick = (k) => median(ticks.map((t) => t[k]));
    results[binary === "1" ? "binary" : "base64"] = {
      worker_messages_ms: pick("workerMessagesMs"), round_trip_ms: pick("roundTripMs"), page_ms: pick("pageMs"),
      json_kb: +(pick("jsonBytes") / 1024).toFixed(1), buffers_kb: +(pick("bufferBytes") / 1024).toFixed(1) };
  }
  console.log(JSON.stringify({ triangles, runs, ...results }, null, 1));
  if (errors.length) console.log("errors:", errors);
  ok = ok && errors.length === 0 && results.binary.json_kb < 10 && results.binary.buffers_kb > 1000
       && results.base64.json_kb > 1000;
} finally {
  await browser.close();
  server.stop();
}
console.log(ok ? "binary meshes check: passed" : "binary meshes check: FAILED");
process.exit(ok ? 0 : 1);
