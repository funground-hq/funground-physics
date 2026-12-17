# Results

Measured numbers about funground-physics itself, each with the machine, the software and how many runs. Newest
first. The tool that made each one is named, so it can be run again.

## Training steps per second (FP-106, the portfolio's SIM-5), 17 Dec 2026

How many steps a second the environments take, on desktop and in Pyodide (the Python that runs inside a web page),
for a 2D task (`Balance`, Box2D) and the 3D task (`Reach3D`, MuJoCo).

**Tools:** `python tools/steps_per_second.py`, then `node tools/steps_per_second.mjs` (Pyodide). They ran one after
the other, not at the same time.

**Machine:** one cloud machine for both: Linux x86-64, an Intel Xeon at 2.10 GHz, 4 cores (each run uses one).
It is a shared cloud machine, so other work on the same hardware may have slowed some runs. The ranges show how much.

**Software:**
- Desktop: CPython 3.13.18.
- Pyodide: Pyodide 314.0.8 (CPython 3.14.2) under Node v22.23.5, with Box2D 3.2.0rc1 and MuJoCo 4.1.0 built for
  WebAssembly.

**Runs:** 5 of each measure. Each table gives the median and the lowest and highest of the five. Before the timed
runs, each task is stepped once untimed, so imports and MuJoCo's first compile are not counted.

**The two measures:**
- **stepping:** `env.step()` with random actions (from `random.Random(5)`), restarting episodes as they end; 5000
  agent steps for Balance and 1000 for Reach3D. This is the environment alone.
- **training:** `cross_entropy()` at a small size, with every `env.step()` it makes counted. Balance: 3
  generations of 10. Reach3D: 2 generations of 5, one episode each. This is the environment and the learner
  together.

An *agent step* is one action. Each agent step is 2 physics steps (`frame_skip`). The last column is physics
steps.

| | Task | Measure | Agent steps a second (median) | Range of the 5 | Physics steps a second |
|---|---|---|---|---|---|
| Desktop | Balance (2D) | stepping | 10,582 | 10,074 to 10,755 | 21,164 |
| Desktop | Balance (2D) | training | 13,964 | 13,630 to 15,890 | 27,929 |
| Desktop | Reach3D (3D) | stepping | 5,065 | 4,950 to 5,965 | 10,130 |
| Desktop | Reach3D (3D) | training | 4,642 | 4,579 to 5,950 | 9,284 |
| Pyodide | Balance (2D) | stepping | 5,832 | 5,679 to 5,898 | 11,664 |
| Pyodide | Balance (2D) | training | 7,548 | 7,436 to 8,882 | 15,097 |
| Pyodide | Reach3D (3D) | stepping | 2,373 | 1,859 to 2,474 | 4,746 |
| Pyodide | Reach3D (3D) | training | 2,152 | 1,902 to 2,438 | 4,303 |

Pyodide's speed as a share of desktop's (median against median):

```
Balance  stepping  ███████████░░░░░░░░░  55 %
Balance  training  ███████████░░░░░░░░░  54 %
Reach3D  stepping  █████████░░░░░░░░░░░  47 %
Reach3D  training  █████████░░░░░░░░░░░  46 %
```

**What it means:**
- In Pyodide, training runs at about half the desktop's speed for 2D and a little under half for 3D, on this
  machine.
- At these rates, an episode of Balance (500 agent steps at most) takes at most about 0.07 s in Pyodide. An episode
  of Reach3D (200 agent steps) takes about 0.09 s.
- Compare like with like: a row against the same row on the other side. The two measures do different work.
  Stepping draws a random action each step, and random actions drop Balance's pole in about 25 agent steps,
  so it restarts often (198 times in 5000 steps). Training's policy is a few multiply-adds. So training reads faster than stepping for Balance, and that
  says nothing about which is cheaper in general.

**What is not claimed:**
- **This is not a browser page.** Node runs WebAssembly in V8, the same engine as Chrome, but without a tab, a
  page's other work (drawing, the page's own scripts) or a browser's limits. Firefox and Safari have their own
  engines. No phone was measured. FP-62's phone numbers count moving bodies in real time,
  not steps a second ([docs/developer/browser.md](docs/developer/browser.md)).
- **Not the same Python version.** Desktop is CPython 3.13 and Pyodide is CPython 3.14. Some of the gap may be the
  version, not WebAssembly.
- **Not other machines.** One machine, measured once (5 runs). Another processor gives other numbers. The
  Pyodide-to-desktop ratio is the part most likely to carry over, and that is not measured either.
- **Not a large learner.** The learner is the small cross-entropy method in the package. PPO (FP-97, desktop only)
  is not measured.

**In short:** on one Intel cloud machine, desktop trains Balance at about 14,000 agent steps a second and Reach3D at
about 4,600. Pyodide under Node manages about 7,500 and 2,200: roughly half. That was in Node, not a browser page.
