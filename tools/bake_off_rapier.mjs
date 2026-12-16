// The concave-shape bake-off in Rapier (FP-91): the same scenes as tools/bake_off_concave.py, on the same meshes.
//
//   python tools/bake_off_concave.py DIR        # writes DIR/cup.json, DIR/ring.json, DIR/scenes.json
//   npm install @dimforge/rapier3d-compat       # Rapier's WebAssembly build, the one a browser would use
//   node tools/bake_off_rapier.mjs DIR
//
// Rapier is y-up; the meshes are z-up, so each vertex (x, y, z) becomes (x, z, -y): a turn, not a mirror.
// Methods: "trimesh", the triangles themselves (exact; Rapier allows them on a moving body too), and
// "decomposition", Rapier's own convex decomposition (V-HACD).
import { readFileSync } from "node:fs";
import { createRequire } from "node:module";
import { performance } from "node:perf_hooks";
import path from "node:path";

const dir = process.argv[2];
const require = createRequire(path.join(process.cwd(), "index.js"));
const RAPIER = require("@dimforge/rapier3d-compat");
await RAPIER.init();

const scenes = JSON.parse(readFileSync(path.join(dir, "scenes.json")));
const load = (name) => {
  const m = JSON.parse(readFileSync(path.join(dir, `${name}.json`)));
  const v = new Float32Array(m.vertices.length);
  for (let i = 0; i < v.length; i += 3) {
    v[i] = m.vertices[i]; v[i + 1] = m.vertices[i + 2]; v[i + 2] = -m.vertices[i + 1];
  }
  return { vertices: v, triangles: new Uint32Array(m.triangles), volume: m.volume };
};
const meshes = { cup: load("cup"), ring: load("ring") };
const { CUP, BALL, RING, PEG, STEPS } = scenes;

function world() {
  const w = new RAPIER.World({ x: 0, y: -9.81, z: 0 });
  w.timestep = 1 / 60;
  w.createCollider(RAPIER.ColliderDesc.cuboid(10, 0.5, 10).setTranslation(0, -0.5, 0).setFriction(1.0));
  return w;
}

function shape(method, mesh) {
  const started = performance.now();
  const desc = method === "trimesh"
    ? RAPIER.ColliderDesc.trimesh(mesh.vertices, mesh.triangles)
    : RAPIER.ColliderDesc.convexDecomposition(mesh.vertices, mesh.triangles);
  return { desc, ms: performance.now() - started };
}

function body(w, desc, y, fixed, mass) {
  const b = w.createRigidBody((fixed ? RAPIER.RigidBodyDesc.fixed() : RAPIER.RigidBodyDesc.dynamic()).setTranslation(0, y, 0));
  desc.setFriction(0.8);
  if (mass !== undefined) desc.setMass(mass);
  const c = w.createCollider(desc, b);
  return { b, c };
}

function ball(w, y, density) {
  const b = w.createRigidBody(RAPIER.RigidBodyDesc.dynamic().setTranslation(0.03, y, 0));
  w.createCollider(RAPIER.ColliderDesc.ball(BALL / 2).setDensity(density).setFriction(0.8), b);
  return b;
}

function run(w, steps = STEPS) {
  const started = performance.now();
  for (let i = 0; i < steps; i++) w.step();
  return (performance.now() - started) / steps;
}

const round = (x, d = 1) => Math.round(x * 10 ** d) / 10 ** d;
const pieces = (c) => (c.shape.type === RAPIER.ShapeType.Compound ? c.shape.shapes.length : 1);

for (const method of ["trimesh", "decomposition"]) {
  {
    const w = world();
    const { desc, ms } = shape(method, meshes.cup);
    const cup = body(w, desc, 0, true);
    const b = ball(w, 0.8, 1000);
    const step = run(w);
    console.log(JSON.stringify({ scene: "cup", engine: "rapier", method, ball_error_mm: round((b.translation().y - CUP.floor - BALL / 2) * 1000),
      pieces: pieces(cup.c), ms_make: round(ms), ms_step: round(step, 3) }));
  }
  {
    const w = world();
    const { desc, ms } = shape(method, meshes.cup);
    const cup = body(w, desc, 0.1, false, meshes.cup.volume * 1000);
    run(w, 60);
    const b = ball(w, 0.8, 300);
    const step = run(w);
    const q = cup.b.rotation();
    const tilt = Math.acos(Math.min(1, Math.abs(1 - 2 * (q.x * q.x + q.z * q.z)))) * 180 / Math.PI;
    console.log(JSON.stringify({ scene: "loose", engine: "rapier", method, cup_error_mm: round(cup.b.translation().y * 1000),
      cup_tilt_deg: round(tilt), ball_error_mm: round((b.translation().y - cup.b.translation().y - CUP.floor - BALL / 2) * 1000),
      pieces: pieces(cup.c), ms_make: round(ms), ms_step: round(step, 3) }));
  }
  {
    const w = world();
    w.createCollider(RAPIER.ColliderDesc.cylinder(PEG.height / 2, PEG.radius).setTranslation(0, PEG.height / 2, 0));
    const { desc, ms } = shape(method, meshes.ring);
    const ring = body(w, desc, PEG.height + 0.1, false, meshes.ring.volume * 1000);
    const step = run(w);
    console.log(JSON.stringify({ scene: "ring", engine: "rapier", method, ring_error_mm: round(ring.b.translation().y * 1000),
      pieces: pieces(ring.c), ms_make: round(ms), ms_step: round(step, 3) }));
  }
}
