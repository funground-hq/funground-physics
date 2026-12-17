# 3 weeks (outline): a printed figure that keeps its balance, on real servos

> **A design note, not a page yet (FP-112).** No code goes with it. It proposes the 3-week rung after the
> [30-minute](30_minutes.md), [3-hour](3_hours.md) and [3-day](3_days.md) pages, and lists what would have to exist
> first. It matches solids' outline for lane A (funground #57). Every name below that is not in a released package
> is a proposal. Every servo figure marked *typical* has not been checked against a part in hand.

## The project

A small printed figure stands on a table. Servos at its joints are driven by an Arduino Uno. The Uno runs a
controller that the learner trained in simulation. It reads how far the figure leans and sets the servo angles, 50
times a second.

Three lanes meet, each at a seam it already owns:

| Lane | Brings | Already has |
|---|---|---|
| solids (lane A) | the figure's printed parts, with pockets that fit the servos | extrude, fit tests, `.volume`, several parts in one 3MF (funground #51 to #57) |
| circuits | the Uno, its program, the servos and a lean sensor, in simulation | the Uno, PWM (`analogWrite`), a servo model in its Rust engine (`servo.rs`: 544 µs is 0°, 2400 µs is 180°, 0.1 s per 60°) |
| physics (this lane) | the figure's body and its servos in simulation, and a trained controller | `Figure` and `stand_in()` (10 joints, 0.97 kg, 33.5 cm tall), `world.servo` with SG90 and MG996R limits, `learn.Stand`, CEM |

```
  week 1: physics               week 2: circuits + physics           week 3: all three, and a printer
  ┌──────────────────┐ weights ┌──────────────────────────────┐ .3mf ┌──────────────────────────────┐
  │ figure + servos  │ ──────► │ the controller in the Uno's  │ ───► │ print, wire, run on real      │
  │ train to stand   │         │ program; Uno ↔ figure on one │      │ servos; measure the gap; v2   │
  │ predict, measure │         │ clock; still holds?          │      │                              │
  └──────────────────┘         └──────────────────────────────┘      └──────────────────────────────┘
        ▲                                                                       │
        └────────────────── the printed parts' real masses go back in ──────────┘
```

**Why this project.** Each lane hands the next one something it did not make. The controller is trained on a
simulated body and must run on a small board's arithmetic; the body is printed and weighs what it weighs. Each
handover is a place the simulation and the real thing can differ, and the learner measures by how much. The finish
is plain: the figure stands, or it does not, and the learner can say why.

**Recommended scope: the stand-in first.** The full figure has 10 servos. In simulation, the best learned
controller so far survives 7 of 10 unseen pushes, against a target of 9 ([DD-009](../../../design/DD-009-learn-to-stand.md)).
A real one will do worse, not better. So the rung should start from a **stand-in**: the figure's legs and torso
printed as one stiff piece, standing on **one servo at the ankle**, tilting forwards and back only. The full figure
is the stretch goal, for learners who finish early. Open question 1 asks if this is right.

**Its foot is a rocker** (FP-113, measured in simulation). On a flat foot the stand-in stands by itself, and holding
the servo still did as well as any controller tried: nothing to learn. On a rocker, a sole curved like the bottom of
a rocking chair, it falls unless the servo rolls the foot under it, as a rider balances a unicycle. That is a real
balance task for one servo. It is built as `learn.ServoStand` ([DD-017](../../../design/DD-017-randomisation-before-hardware.md)).

```
   stand-in (one servo)                 full figure (stretch: 10 servos)
        ┌─┐  torso, legs: one piece          ┌─┐
        │ │  ◀── lean sensor                 │ │
        │ │                                hip ●   ●
        │ │                               knee ●   ●
   ankle●  ◀── one SG90                   ankle ●   ●
      ╰───╯  printed rocker foot              ▀▀▀ ▀▀▀
```

## Week by week

| Week | The learner makes | Skills learned | Lanes |
|---|---|---|---|
| **1 The figure in simulation** | The stand-in on one servo; a hand-tuned rule (a PID) and a trained controller (CEM, a linear policy) that keep it up; a table of time held and hardest push survived for both; the masses from solids' parts put into the body | Choosing a servo from its torque and speed (example 27's question: SG90 or MG996R?); why a servo's top speed limits a controller; scoring on starts it never trained on; reading `explain()` lines for what the simulation assumes | physics, with solids' masses |
| **2 The controller on the Uno** | The same controller written into the Uno's program: read the lean, multiply by the weights, write the servo angle; the simulated Uno driving the simulated figure, on one shared clock; the table again, now with the Uno in the loop | A policy is a few numbers; putting them in a program; 50 servo frames a second against 30 decisions; the Uno's `float` (32 bits, not Python's 64); a sensor that is a little late and a little noisy; measuring what each costs | circuits, physics |
| **3 Print, wire, measure** | The parts printed and weighed; the servo and sensor wired; the figure on the table, run by the program from week 2; a table of predicted against measured; a version 2 with one thing changed (a measured mass, the servo's real speed, a lower gain) | Weighing parts and putting real numbers back into the model; noticing one change at a time; a servo's power supply (it is not the Uno's 5 V pin); writing up what differed and by how much | solids, circuits, physics, a printer |

**Predictions to write down**, one or more each week, in the style of the shorter rungs:

- Week 1: how long the stand-in stays up with the servo held still; whether an SG90 is fast enough to catch a lean
  of 5°; whether the learned controller beats the PID on starts it never saw.
- Week 2: how much shorter the hold gets when the controller runs on the Uno's floats, and when the sensor is 20 ms
  late; which of the two costs more.
- Week 3: the printed parts' weight against the model's (from `.volume` and the plastic's density); how many
  seconds the real figure stands; whether version 2 stands longer, and why.

## What will differ between the simulation and the real figure

The page will say this plainly, before week 3, so the learner predicts each gap instead of discovering it. The
middle column is what the simulation does today.

| Difference | In the simulation now | On the table |
|---|---|---|
| The servo's speed and torque | SG90 at 0.10 s per 60° and 0.18 N·m, *typical*; MG996R likewise | sheets differ from seller to seller (1.2 to 1.8 kgf·cm for an SG90); speed drops with load and supply voltage |
| Gear play and the dead band | none: the horn goes exactly where it is sent | a few degrees of play, and a band of small changes the servo ignores |
| The servo's update rate | the controller decides 30 times a second | 50 pulses a second; the servo's own loop adds delay |
| The lean sensor | exact and on time | noisy and a little late; drifts if it is a gyroscope alone |
| The body | masses from the rig, or from solids' `.volume` × a density | printed parts vary with infill and walls; wires and the horn add mass |
| The foot on the table | one friction figure | the table, dust, the foot's print lines |
| The arithmetic | Python's 64-bit floats, bit-identical on every computer ([FP-ADR-0041](../../../adr/0041-numbers-read-back-and-random-draws-come-from-exact-arithmetic.md)) | the Uno's 32-bit `float`; the same policy gives slightly different angles |
| Power | the servo always gets its volts | a stalled SG90 draws far more than the USB port gives; the supply sags and the Uno can reset |

**What the rung can promise.** The simulation can say which controller is better, and roughly how much a delay or a
weaker servo costs. It cannot promise that the real figure stands for the same time. Week 3 measures the gap; the
page will not hide it.

## What it needs that does not exist yet

None of these are built. Each is a proposal for the lane that owns it, to be agreed before the page is written.

| Need | Lane | Why | Note |
|---|---|---|---|
| A **servo part** in the Python package (`c.servo(pin)`), with the horn's angle readable each step | circuits | The Rust engine has `servo.rs` and the browser build has `servoState`; the Python package does not offer a servo yet | Its pulse widths and speed should match physics' `SG90` spec, or both say why not |
| A **lean sensor** part (for example an MPU-6050 on I2C), fed from outside the circuit | circuits | Week 2's program reads the lean; today circuits has no motion sensor | The value it reports comes from physics each step (next row) |
| **Linking a circuit to a physics world** on one clock, in SI units: the servo's target out, the lean in | core (the clock's `link`), then circuits and physics | ADR-P2 names this ("a servo turning a physics joint"); core's `Clock` has no `link` yet | Circuits lists it under "still to do" in its `Simulation_Clock.md` |
| A **one-servo stand-in** environment | physics | Today's `learn.Stand` is the full figure with four offsets | **Built in FP-113** as `learn.ServoStand`, on a rocker foot; simulation, real hardware not tested |
| **Sim-to-real knobs** on an environment: sensor delay and noise, servo dead band and play, randomised masses | physics | So week 1 can train against the gaps in the table above, and week 2 can measure each | **Built in FP-113** as `learn.Gaps`, every range a guess ([FP-ADR-0043](../../../adr/0043-the-gaps-to-real-hardware-are-knobs-drawn-by-seed.md)); gear play is not modelled yet |
| **The controller on the computer, driving the board**: the trained controller as a plain file, and a runner with no physics | physics | So the controller can leave the simulation before the Uno runs it | **Built in FP-114**: `stand_in_controller`, bit-identical to the simulation; the seam for fg_link (DEV-26) is named; FP-115 adds `examples/controllers/uno_link.py`, a link on #64's `uno.py`, tested against a fake board only |
| **Writing a policy out as Uno code** (the weights as a C array and the multiply), with a check that 32-bit floats give the same actions to within a stated amount | physics | Week 2 must not ask learners to copy weights by hand | A tool first, `tools/policy_to_sketch.py`, before any public name |
| The figure's **printed parts from the rig**: each bone a printable solid with a pocket sized for its servo | solids | The figure exists only as capsules and boxes in physics | Servo pocket sizes come from the part's body (circuits' `bodies.py` or solids' own) |
| **Masses from the printed parts back into the rig** | solids and physics | So week 3's version 2 uses weighed or computed masses | `.volume` × density exists in solids; the rig takes masses today |
| A **real rig** for the full figure | animation (ANI-21) | The stretch goal; `stand_in()` says it stands in for it | Not needed for the one-servo stand-in |

## Open questions

1. **Stand-in or full figure?** The one-servo stand-in makes the rung finishable in 3 weeks. Is the full figure
   right as a stretch goal, or should it wait for a later rung?
2. **Which lean sensor?** An accelerometer and gyroscope board (MPU-6050) is cheap and common, but needs filtering.
   A tilt switch is simpler but gives only "leaning" or "not". Which one does circuits want to model?
3. **Where does the controller run in week 2?** On the simulated Uno, in its program (more honest, needs the sketch
   tool), or in Python beside the circuit (simpler, but week 3 then changes two things at once)?
4. **Power.** A servo needs its own supply. Does circuits model the supply sagging under a stalled servo (ADR-P2's
   servo test mentions it), and does the page require it?
5. **Learners without hardware.** Week 3 needs a printer, an Uno, a servo and a sensor. Is weeks 1 and 2 plus a
   printed, unpowered figure enough to finish the rung?
6. **The browser.** All three lanes have a Pyodide build, but training ran at about half the desktop's speed in the
   browser (FP-106: 54% for Balance, 46% for Reach3D). Does the 3-week page promise the browser, or only a computer?
7. **Which lane hosts the page?** It spans three lanes. Default from coordination (17 Dec): **physics hosts it**,
   linking out to the solids and circuits ladders. Samir can overturn it.

## In short

- Proposed: a printed figure kept upright by servos, driven by a simulated (then real) Uno, running a controller
  trained in simulation. Start with a one-servo stand-in on a rocker foot; the full 10-servo figure is a stretch goal.
- Week 1 trains it in simulation, week 2 puts the controller on the Uno, week 3 prints, wires and measures the gap.
- Sim-to-real: servo speed and play, sensor noise and delay, the Uno's 32-bit floats, printed masses and power will
  all differ; the page asks the learner to predict each and measure it.
- Before it can be written: a Python servo part and a lean sensor (circuits), linking a circuit to a world on one
  clock (core), a policy-to-sketch tool (physics), printed parts from the rig (solids), and answers to the open
  questions. The one-servo environment and its sim-to-real knobs now exist (FP-113, simulation only).
