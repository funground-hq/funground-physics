// SIM-3 (FP-105): tools/same_seed.py's fingerprint in Pyodide (WebAssembly, the browser's Python), under Node,
// checked against tests/same_seed_reference.json, the reference made on Linux with CPython.
//     PYODIDE_DIR=... BOX2D_WHEEL=... [MUJOCO_WHEEL=...] node tools/same_seed.mjs
// The Pyodide set-up (core's Clock, a drawing stand-in) is in tools/_pyodide.mjs.
import { readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { MUJOCO_WHEEL, ROOT, physicsPyodide } from "./_pyodide.mjs";

const py = await physicsPyodide(["same_seed.py"]);
const result = await py.runPythonAsync(`
import json
import same_seed
json.dumps(same_seed.fingerprints(mujoco=${MUJOCO_WHEEL ? "True" : "False"}))
`);
if (process.env.TRACE_OUT) {
  writeFileSync(process.env.TRACE_OUT,
    await py.runPythonAsync(`json.dumps(same_seed.traces(mujoco=${MUJOCO_WHEEL ? "True" : "False"}))`));
}
const mine = JSON.parse(result);
const reference = JSON.parse(readFileSync(join(ROOT, "tests", "same_seed_reference.json"), "utf8"));
const PLATFORM_BOUND = ["reach3d clock"];          // MuJoCo's C maths: see tools/same_seed.py
const compared = Object.keys(reference).filter((k) => k in mine);
const different = compared.filter((k) => mine[k] !== reference[k]);
const differ = different.filter((k) => !PLATFORM_BOUND.includes(k));
const bound = different.filter((k) => PLATFORM_BOUND.includes(k));
console.log(JSON.stringify({ pyodide: mine, compared, differ, bound_to_the_machine_and_different: bound }, null, 1));
console.log(differ.length ? `DIFFERENT from the reference: ${differ.join(", ")}` : "same as the reference");
if (bound.length) console.log(`bound to the machine, and different here: ${bound.join(", ")}`);
process.exit(differ.length ? 1 : 0);
