// FP-67: input in the browser. Opens web/demo.html with web/input_world.py (one box on a floor) in headless
// Chromium and drives it with real input events:
//   1. mouse: press on the box, move up      -> the box rises (it is held)
//   2. mouse: press on empty floor, move     -> the camera turns (`around` changes), the box stays put
//   3. wheel: two notches towards you        -> the camera comes closer (`distance` shrinks)
//   4. touch: a phone-sized page, a finger drags the box up -> the box rises (Pointer Events from touch)
//   5. pinch: two fingers spread apart       -> the camera comes closer; the box is not grabbed
//   node tools/check_input.mjs        needs PYODIDE_DIR, MUJOCO_WHEEL and web/node_modules, as check_demo.mjs
import path from "node:path";
import { startBrowser, startServer } from "./web_check.mjs";

const pyodideDir = process.env.PYODIDE_DIR, wheel = process.env.MUJOCO_WHEEL;
if (!pyodideDir || !wheel) { console.error("set PYODIDE_DIR and MUJOCO_WHEEL"); process.exit(2); }
const server = await startServer([`/pyodide/=${pyodideDir}`, `/wheels/=${path.dirname(path.resolve(wheel))}`]);
const browser = await startBrowser();
const url = `${server.url}web/demo.html?sketch=input_world.py&wheel=/wheels/${path.basename(wheel)}`;
const results = {};
const errors = [];

async function open(options) {
  const context = await browser.newContext(options);
  const page = await context.newPage();
  page.on("pageerror", (e) => errors.push(String(e)));
  page.on("console", (m) => { if (m.type() === "error") errors.push(m.text()); });
  await page.goto(url);
  await page.waitForFunction(() => window.demo.error || (window.demo.ready && window.demo.frames > 30), null,
                             { timeout: 120000 });
  return page;
}
const status = (page) => page.evaluate(() => window.demo.status);
const settle = (page, frames = 20) => page.evaluate((n) => new Promise((done) => {
  const until = window.demo.frames + n;
  (function wait() { window.demo.frames >= until ? done() : requestAnimationFrame(wait); })();
}), frames);
async function boxOnScreen(page) {               // the box's centre, in page pixels
  return page.evaluate(() => {
    const [box] = window.demo.viewer.instances().filter((i) => i.layer >= 0 && i.position[2] > 0.1);
    const [x, y] = window.demo.viewer.project(...box.position);
    const r = document.querySelector("canvas").getBoundingClientRect();
    return [r.left + x, r.top + y];
  });
}
async function moveSlowly(page, mouse, [x0, y0], [x1, y1], frames = 30) {
  for (let i = 1; i <= frames; i++) {
    await mouse(x0 + (x1 - x0) * i / frames, y0 + (y1 - y0) * i / frames);
    await settle(page, 1);
  }
}

let ok = false;
try {
  // Mouse and wheel, on a desktop-sized page.
  const page = await open({ viewport: { width: 800, height: 500 } });
  const start = await status(page);
  const at = await boxOnScreen(page);
  await page.mouse.move(...at);
  await page.mouse.down();
  await moveSlowly(page, (x, y) => page.mouse.move(x, y), at, [at[0], at[1] - 120]);
  const lifted = await status(page);
  await page.mouse.up();
  await settle(page, 90);                        // let it fall back and come to rest
  results.mouse_drag = { box_z_before: start.box[2], box_z_held: lifted.box[2] };

  const before = await status(page);
  await page.mouse.move(100, 450);               // the floor near the bottom-left corner, away from the box
  await page.mouse.down();
  await moveSlowly(page, (x, y) => page.mouse.move(x, y), [100, 450], [300, 450]);
  await page.mouse.up();
  await settle(page, 5);
  const turned = await status(page);
  results.mouse_orbit = { around_before: before.around, around_after: turned.around,
                          box_moved: Math.hypot(...turned.box.map((v, i) => v - before.box[i])) };

  await page.mouse.move(400, 250);
  for (let i = 0; i < 2; i++) { await page.mouse.wheel(0, -100); await settle(page, 3); }
  const zoomed = await status(page);
  results.wheel = { distance_before: turned.distance, distance_after: zoomed.distance };

  // Touch, on a phone-sized page: Playwright's touchscreen only taps, so send CDP touch events for a drag.
  const phone = await open({ viewport: { width: 390, height: 700 }, hasTouch: true, isMobile: true, deviceScaleFactor: 2 });
  const cdp = await phone.context().newCDPSession(phone);
  const touch = (type, x, y) => cdp.send("Input.dispatchTouchEvent",
                                         { type, touchPoints: type === "touchEnd" ? [] : [{ x, y, id: 1 }] });
  const t0 = await status(phone);
  const p = await boxOnScreen(phone);
  await touch("touchStart", ...p);
  await settle(phone, 2);
  await moveSlowly(phone, (x, y) => touch("touchMove", x, y), p, [p[0], p[1] - 120]);
  const t1 = await status(phone);
  await touch("touchEnd", 0, 0);
  results.touch_drag = { box_z_before: t0.box[2], box_z_held: t1.box[2] };
  await settle(phone, 90);

  const pinchFrom = await status(phone);
  const fingers = (spread) => [{ x: p[0] - spread, y: p[1], id: 1 }, { x: p[0] + spread, y: p[1], id: 2 }];
  await cdp.send("Input.dispatchTouchEvent", { type: "touchStart", touchPoints: fingers(40) });
  await settle(phone, 2);
  for (let spread = 45; spread <= 120; spread += 5) {
    await cdp.send("Input.dispatchTouchEvent", { type: "touchMove", touchPoints: fingers(spread) });
    await settle(phone, 1);
  }
  await cdp.send("Input.dispatchTouchEvent", { type: "touchEnd", touchPoints: [] });
  await settle(phone, 5);
  const pinchTo = await status(phone);
  results.pinch = { distance_before: pinchFrom.distance, distance_after: pinchTo.distance,
                    box_z: pinchTo.box[2] };

  console.log(JSON.stringify(results, null, 1));
  if (errors.length) console.log("page errors:", errors);
  ok = errors.length === 0
    && results.mouse_drag.box_z_held > results.mouse_drag.box_z_before + 0.3
    && Math.abs(results.mouse_orbit.around_after - results.mouse_orbit.around_before) > 5
    && results.mouse_orbit.box_moved < 0.05
    && results.wheel.distance_after < results.wheel.distance_before * 0.9
    && results.touch_drag.box_z_held > results.touch_drag.box_z_before + 0.3
    && results.pinch.distance_after < results.pinch.distance_before * 0.6   // fingers 3x apart: about 3x closer
    && results.pinch.box_z < 0.6;                                          // two fingers never grab
} finally {
  await browser.close();
  server.stop();
}
console.log(ok ? "input check: passed" : "input check: FAILED");
process.exit(ok ? 0 : 1);
