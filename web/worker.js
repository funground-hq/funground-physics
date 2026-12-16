// The physics side of the browser demo (DD-002, FP-ADR-0023): Pyodide in a Web Worker.
//
// a sketch may also define pointer(world, x, y, pressed, width, height, zoom) to handle input itself, and
// status(world) -> a small JSON-able dict that the page keeps as demo.status (for checks).
// page -> worker  {type: "start", pyodide, wheel, package, sketch, options}   URLs; options: the page's query
//                                                                             string, as sketch.options
//                 {type: "tick", seconds, pointer}                    one at a time: the page waits for the reply;
//                   pointer: {x, y, pressed, width, height, zoom}, a snapshot (FP-ADR-0029), or null
// worker -> page  {type: "status", text}
//                 {type: "ready", timings}
//                 {type: "messages", json, stepMs, steps, wireMs, status, buffers}
//                                                                     buffers: mesh arrays (Uint8Array) that
//                                                                     mesh messages name by index (FP-ADR-0031);
//                                                                     json: the wire messages, one JSON string;
//                                                                     steps: physics steps in this tick
//                 {type: "error", text}
let py = null;
let tick = null;

async function start({ pyodide, wheel, package: packageURL, sketch, options = {} }) {
  const t0 = performance.now();
  const status = (text) => postMessage({ type: "status", text });
  status("starting Python…");
  const { loadPyodide } = await import(new URL("pyodide.mjs", pyodide).href);
  py = await loadPyodide({ indexURL: pyodide });
  const t1 = performance.now();
  status("loading numpy and MuJoCo…");
  await py.loadPackage(["numpy", wheel], { messageCallback: () => {} });
  const t2 = performance.now();
  status("loading funground_physics…");
  const [zip, source] = await Promise.all([fetch(packageURL), fetch(sketch)]);
  if (!zip.ok || !source.ok) throw new Error(`could not fetch ${zip.ok ? sketch : packageURL}`);
  py.unpackArchive(await zip.arrayBuffer(), "zip", { extractDir: "/home/pyodide" });
  py.FS.writeFile("/home/pyodide/sketch.py", await source.text());
  py.globals.set("page_options", JSON.stringify(options));
  py.runPython(`
import json, sys, time
sys.path.insert(0, "/home/pyodide")
import sketch
sketch.options = json.loads(page_options)
from funground_physics.three import WireSender
world = sketch.setup()
sender = WireSender(binary=sketch.options.get("binary", "1") != "0")   # FP-ADR-0031; ?binary=0 for base64

def tick(seconds, pointer_json):
    if pointer_json:
        pointer = json.loads(pointer_json)
        (sketch.pointer(world, **pointer) if hasattr(sketch, "pointer") else world.handle_pointer(**pointer))
    t, steps = time.perf_counter(), world.steps
    sketch.update(world, seconds) if hasattr(sketch, "update") else world.update(seconds)
    t1 = time.perf_counter()
    text = json.dumps(sender.messages(world))
    buffers = sender.take_buffers()
    status = json.dumps(sketch.status(world)) if hasattr(sketch, "status") else None
    return text, (t1 - t) * 1000, world.steps - steps, (time.perf_counter() - t1) * 1000, status, buffers
`);
  tick = py.globals.get("tick");
  const t3 = performance.now();
  postMessage({ type: "ready", timings: { pythonMs: Math.round(t1 - t0), packagesMs: Math.round(t2 - t1),
                                          sketchMs: Math.round(t3 - t2), totalMs: Math.round(t3 - t0) } });
}

onmessage = async ({ data }) => {
  try {
    if (data.type === "start") await start(data);
    else if (data.type === "tick") {
      const seconds = Math.min(Math.max(data.seconds, 0), 0.1);          // a long pause is not a long fall
      const result = tick(seconds, data.pointer ? JSON.stringify(data.pointer) : null);
      const [json, stepMs, steps, wireMs, status, buffers] = result.toJs();   // buffers: Uint8Arrays, own memory
      result.destroy();
      postMessage({ type: "messages", json, stepMs, steps, wireMs, status, buffers },
                  buffers.map((b) => b.buffer));                              // transferred, not copied
    }
  } catch (error) {
    postMessage({ type: "error", text: String(error.message || error) });
  }
};
