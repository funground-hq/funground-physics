// SIM-3 (FP-105): tools/same_seed.py's fingerprint in Pyodide (WebAssembly, the browser's Python), under Node,
// checked against tests/same_seed_reference.json, the reference made on Linux with CPython.
//     PYODIDE_DIR=... BOX2D_WHEEL=... [MUJOCO_WHEEL=...] node tools/same_seed.mjs
// Core's Clock is loaded from the installed funground ($PYTHON finds it); the rest of funground (drawing) is a
// stand-in that does nothing, as in wasm/smoke.mjs: these runs draw nothing.
import { execFileSync } from "node:child_process";
import { readFileSync, readdirSync, statSync, writeFileSync } from "node:fs";
import { basename, dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const { PYODIDE_DIR, BOX2D_WHEEL, MUJOCO_WHEEL } = process.env;
if (!PYODIDE_DIR || !BOX2D_WHEEL) { console.error("set PYODIDE_DIR and BOX2D_WHEEL (MUJOCO_WHEEL for the 3D run)"); process.exit(2); }
const funground = execFileSync(process.env.PYTHON ?? "python3",
  ["-c", "import funground, os; print(os.path.dirname(funground.__file__))"], { encoding: "utf8" }).trim();

const { loadPyodide } = await import(pathToFileURL(join(PYODIDE_DIR, "pyodide.mjs")).href);
const py = await loadPyodide({ indexURL: PYODIDE_DIR });
await py.loadPackage(["cffi", ...(MUJOCO_WHEEL ? ["numpy", resolve(MUJOCO_WHEEL)] : [])], { messageCallback: () => {} });
py.FS.writeFile("/tmp/" + basename(BOX2D_WHEEL), readFileSync(BOX2D_WHEEL));

function copy(from, to) {                       // .py files, every subpackage
  py.FS.mkdirTree(to);
  for (const name of readdirSync(from)) {
    const path = join(from, name);
    if (statSync(path).isDirectory()) { if (name !== "__pycache__") copy(path, `${to}/${name}`); }
    else if (name.endsWith(".py")) py.FS.writeFile(`${to}/${name}`, readFileSync(path));
  }
}
copy(join(ROOT, "funground_physics"), "/home/pyodide/funground_physics");
copy(join(funground, "_simulation"), "/home/pyodide/funground/_simulation");          // core's Clock, as it is
py.FS.writeFile("/home/pyodide/funground/__init__.py", `# drawing: a stand-in that draws nothing
delta_time = 1 / 60

class _Colour:
    def __init__(self, r, g, b, a):
        self.r, self.g, self.b, self.a = r, g, b, a

def color(*args):          # colours as funground parses them, from physics' own table (no drawing needed)
    from funground_physics.three import _colors
    return _Colour(*(v * 255 for v in _colors.parse(args[0] if len(args) == 1 else args)))

def __getattr__(name):
    return lambda *args, **kwargs: None
`);
py.FS.writeFile("/home/pyodide/same_seed.py", readFileSync(join(ROOT, "tools", "same_seed.py")));

const result = await py.runPythonAsync(`
import json, site, sys, zipfile
zipfile.ZipFile("/tmp/${basename(BOX2D_WHEEL)}").extractall(site.getsitepackages()[0])
sys.path.insert(0, "/home/pyodide")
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
console.log(JSON.stringify({ pyodide: mine, compared, differ, bound_to_the_platform_and_different: bound }, null, 1));
console.log(differ.length ? `DIFFERENT from the reference: ${differ.join(", ")}` : "same as the reference");
if (bound.length) console.log(`bound to the platform, and different here: ${bound.join(", ")}`);
process.exit(differ.length ? 1 : 0);
