# Locked environments (S-488)

Two virtual environments on the maintainer's machine, each made from a hash-locked file kept here, so physics' tests
run locally before a merge ask. funground keeps the core, solid and integrated locks in its own `locks/`. CI does not
use these files. Python 3.14, Windows x86_64.

| Environment | Folder | Lock | What it is |
|---|---|---|---|
| full | `.venv` | `dev.lock.txt` | funground-physics `[dev]`: 2D, 3D, learning and the tests |
| 2D only | `.venv-2d` | `2d.lock.txt` | what a learner installs (no numpy), plus pytest |

`pins.txt` holds versions on purpose: funground's own dependencies at the versions funground's CI tests with (a copy
of the first block of funground's `tests/constraints.txt`: keep the two equal), the test tools at funground's
versions, and mujoco-core at 4.1.0.

## Make an environment

From this repository's folder, with Python 3.14's own `python.exe`, for example the full one:

```
python -m venv .venv
.venv\Scripts\python.exe -m pip install --require-hashes --only-binary :all: --no-deps -r locks\dev.lock.txt
.venv\Scripts\python.exe -m pip install --no-deps -e ..\playground -e .
.venv\Scripts\python.exe -m pip check
```

funground and funground-physics come from their checkouts (`..\playground` is funground's), editable, with `--no-deps`.

## Run the tests

- full: `.venv\Scripts\python.exe -m pytest -q`
- 2D only: the 3D tests do not yet skip without numpy (S-488 found 8 files and 7 tests), so leave them out:
  `--ignore` `tests/test_binary_meshes.py`, `test_clock.py`, `test_honest.py`, `test_pieces.py`, `test_solid_bodies.py`,
  `test_three.py`, `test_tilt.py`, `test_wire.py`, and `--deselect` the `reach3d` and `stand` cases of
  `tests/test_env_on_clock.py` and `tests/test_learn.py` and `tests/test_learn.py::test_random_and_keyboard_players`.

## Remake a lock

Edit the `.in` file or `pins.txt`, then from `locks\`:

```
uv pip compile dev.in --generate-hashes --no-build --python-version 3.14 --python-platform x86_64-pc-windows-msvc --no-emit-package funground --no-emit-package funground-physics -o dev.lock.txt
```

`--no-build` resolves from wheels only and installs nothing, so the new lock can be read before anything is installed.
Add `--system-certs` if uv cannot verify PyPI's certificate on this connection.
