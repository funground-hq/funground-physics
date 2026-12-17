// SIM-5 (FP-106): tools/steps_per_second.py in Pyodide (WebAssembly, the browser's Python), under Node.
//     PYODIDE_DIR=... BOX2D_WHEEL=... [MUJOCO_WHEEL=...] [RUNS=5] node tools/steps_per_second.mjs
// Node runs WebAssembly in V8, Chrome's engine, but this is not a browser page: no tab, no page's other work, no
// phone. The Pyodide set-up is in tools/_pyodide.mjs.
import { cpus, machine } from "node:os";
import { MUJOCO_WHEEL, physicsPyodide } from "./_pyodide.mjs";

const host = `${process.platform} ${machine()}, ${cpus()[0].model}`.replace(/"/g, "");

const py = await physicsPyodide(["steps_per_second.py"]);
// Python prints its own result: a string returned to Node after the 5-run MuJoCo measure came back as zero bytes
// (not investigated; the 1-run measure returned it fine), so nothing is handed back across.
await py.runPythonAsync(`
import json, steps_per_second as s
r = s.measure(${Number(process.env.RUNS ?? 5)}, mujoco=${MUJOCO_WHEEL ? "True" : "False"})
r["node"] = "${process.version}"; r["machine"] = "${host} (WebAssembly wasm32)"; r["pyodide"] = "${py.version}"
print(json.dumps(r, indent=1))
print(s.table(r, "Pyodide ${py.version} under Node ${process.version}"))
`);
