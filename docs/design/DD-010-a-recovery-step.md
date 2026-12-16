# DD-010: A recovery step: the cheapest way to one

| | |
|---|---|
| Stories | FP-100 (the portfolio's SIM-30, S-463), an explore; FP-101, path step 1 |
| Status | Explored 16 Dec 2026: a design note and one measured spike. Path step 1 measured the same day: a planned scripted step does not reach half (FP-101) |
| Builds on | [DD-009](DD-009-learn-to-stand.md) (FP-98: push 5 needs a step), [FP-ADR-0040](../adr/0040-a-figures-servos-are-mounted-to-fit-its-joints.md) (the servos) |

## The question

FP-98 showed that no ankle or hip response, written or learned, keeps the stand-in up when a push 5 (a kick of
0.5 m/s to the torso) comes along its feet. A person would take a step. What is the cheapest way to get the stand-in
to take one recovery step: a scripted step first, then a learned one?

## What a step has to do, and how long it has

```
   push    leans 3°                                         falls (45°)
    │        │◀──────────── about 0.47 s (14 agent steps) ────────▶│
    ▼        ▼                                                       ▼
   ─┬───────┬─────────────┬─────────────────┬──────────────────────┬──▶ time
            detect   shift the weight   swing the free leg     put it down,
                     onto one leg       toward the fall        then catch the body
```

- **Time.** Standing still, the six fatal pushes (seeds 2, 9, 10, 11, 12, 15) take it from 3° of lean to 45° in
  about 0.47 s. A small body falls fast: a pendulum's time scale is √(height ÷ g), 0.13 s for this figure's balance
  point (17 cm up), against about 0.32 s for a person's (1 m up).
- **Servos.** An MG996R turns at most 353 °/s, and FP-90's model slows it as it nears its target (15 °/s for each
  degree still to go). A 40° swing takes it about 0.2 s. A step needs at least two such moves, one after the other.
- **Weight.** A leg with weight on it cannot lift. Bending its knee moves the body instead of the foot (measured:
  with the hip at 30° forward and the knee at 40°, the foot rose 6 mm and the torso moved back 1.7 cm). A step must first move the
  weight onto the other leg, sideways, and that move takes time it does not have.

## The spike: one scripted step (`tools/step_spike.py`, 25 s)

When the torso leans 3° along the feet: shift the weight onto the right leg (hip and ankle rolls, ±8° or none),
then swing the left leg 10° to 30° toward the fall with the knee bent 40° or 70°, then put it down with the foot
level. 36 such steps, at the MG996R's speed and with servos 4 times faster (a what-if, not a part):

| On the six fatal pushes | catches | lasts (steps; standing still: 77, 77, 85, 78, 76, 76) |
|---|---|---|
| the best scripted step, MG996R speed | **1 of 6** (2 of 36 steps catch any) | 85, 79, **300**, 85, 76, 82 |
| the best scripted step, servos 4 times faster | **1 of 6** (2 of 36) | 78, 96, **300**, 94, 99, 77 |

The one it catches is seed 10: the slowest fall of the six. Faster servos make the others last longer (by up to
0.8 s), not survive. **A step thrown together after the push starts is too late and too crude**, and speed alone
does not fix it.

## The cheapest ways to a step, in order

1. **A planned scripted step, on a test that leaves time for one.** Before learning anything, show that one step
   can work at all.
   - A test where standing still falls *slowly*: a longer, gentler shove instead of a kick, so the fall takes a
     second or more. The step is then about placement, not a race.
   - The step's place from the **capture point**: where the balance point would come to rest if the foot were
     there, the balance point's position plus its speed × 0.13 s. The step's direction and length come from it.
   - The order fixed: shift the weight (hip and ankle rolls), lift, swing, place, then straighten. Each phase
     waits for the last (servo arrived, or a time).
   - Cost: one tool or example and one test; no package change except per-leg poses, which `Figure.pose`
     already allows.
2. **The environment learns per leg.** `Stand` sets both legs alike (4 or 5 actions). Stepping needs each leg its
   own hip, knee and ankle: 10 actions, an option such as `Stand(legs="each")`. Small and backwards-compatible.
3. **A learned step, with PPO** (desktop, FP-97's tool), on the same slow-fall test first, then on push 5. A reward
   that also pays for the feet staying under the balance point would help it find a step. Cost: hours of training
   a run, not minutes; per-leg actions first.
4. **Changes to the body**, if 1 to 3 show the stand-in cannot step in time: lighter legs, a lower balance point,
   faster servos (a part with the speed, from a datasheet). These are figure changes and say so in its lines, as
   FP-95's heel did.

## Path step 1, measured: a planned scripted step (FP-101, `tools/scripted_step.py`, 10 s)

### The test case

**SIM-27's push 4 with the heel as built (4 cm)**: a 0.1 s kick of 0.4 m/s to the torso at 2, 5 and 8 s, seeds 1 to
40 for the test and 500 to 539 for tuning. Standing still falls on 27 of the 40 test seeds. Its falls come in two
kinds: about 0.5 s after a kick, or 1.1 to 1.4 s after, and the slow ones leave room for two servo moves
(about 0.2 s each).

The slow-shove test that path step 1 first proposed was tried and dropped:

- **A 6 cm heel never falls under a shove.** A slow fall needs the 4 cm heel.
- **With the 4 cm heel, a shove that fells it is not a fair test of a step.** A shove of 1.5 m/s² for 1 s fells
  13 of seeds 500-539. It is three times a push 5's change of speed, and it keeps pushing while the foot is in the
  air. The step stands on **0 of the 13** at the MG996R's speed, and on 0 with servos four times faster
  (`--shove`).
- **What the traces show.** The whole figure tips back over its heels as one block. The swing foot gets about
  3 cm before the stance foot lifts too.

`Stand(push_seconds=)` makes that shove; it stays, and is tested, for whoever tries a slower push next.

### The step

**Capture point**: the balance point plus its speed × √(height ÷ g). It is where a foot would have to be to stop the
fall; for this figure √(height ÷ g) is 0.13 s.

The step's order:

1. **Watch.** Before 1.9 s, note where the balance point rests.
2. **Trigger.** Once the capture point is more than D from that rest point, take one step. It is the only step of
   the episode.
3. **Shift.** Hip rolls R° and ankle rolls −R° move the weight onto the leg the fall is not going toward.
4. **Lift and swing.** The swing hip pitches toward a target K m from the foot, in the direction the capture point
   moved. The knee bends LIFT° for T_LIFT s, and the ankle keeps the foot level.
5. **Place.** The knee straightens and the foot goes down.

There are no per-leg actions in `Stand` (path step 2). A script needs none, because `Figure.pose` already sets each
leg on its own.

### Results

192 settings were tried on the 29 tuning seeds where standing still falls:

| Setting | Values tried |
|---|---|
| R | 0, 8 |
| T_SHIFT | 0, 0.05 s |
| LIFT | 30°, 50° |
| T_LIFT | 0.05, 0.1 s |
| K | 4, 6, 8 cm |
| roll sign | ± |
| D | 5, 10 mm |

The best setting outlasts the fatal kick on 10 of the 29. On the 27 unseen test fallers it does this:

| Seeds 1-40, push 4, heel as built | Standing still | The scripted step |
|---|---|---|
| Stands to the end | 13 of 40 | **9 of 40** |
| Of the 27 where standing still falls: outlasts the fatal kick | 0 | **6** (half would be 13.5) |
| Of the 27 where standing still falls: stands to the end | 0 | **4** |
| Of the 13 where standing still stands: falls | 0 | **8** |

**It does not reach half; it does worse than standing still.** The reason is the trigger, and changing it does not
help. Here is a sweep of D on the tuning seeds (`--sweep`), with the other settings fixed:

```
  D, when to step     early (5-10 mm)          late (20-30 mm)           too late (45 mm)
  falls caught        4-5 of 29                3 of 29 or none           none
  standers kept       5-6 of 11                4-8 of 11                 all 11
                      ▲                                                  ▲
                      every kick moves the capture point this much,      by the time it has moved this far,
                      so it steps on kicks it would have stood through   a step is too late
```

The capture point moves just as far in the first tenth of a second after a kick it survives as after one that
fells it. A trigger early enough to help also fires on harmless kicks. And on a figure this small, taking the weight
off one leg is itself a push big enough to fell it.

### The verdict for path step 1

Within this family of scripted steps, on this figure, one step cannot catch half the unseen falls: 4 to 6 of 27
against 13.5. This is shown by measurement, not proven for every step that could be written. Three things stand in
the way, and none of them is a tuning problem:

- **No early warning.** Nothing tells a fatal kick from a harmless one in time.
- **Lifting a foot is itself a push.** It costs more falls than it saves.
- **No time.** The fast falls (about 0.5 s) leave no room for shift, lift and place.

That points at path step 4, the body, before path steps 2 and 3. The figure would need some of these:

- feet that hold it longer (FP-95's 6 cm heel already turns every shove into a stand);
- a lower balance point;
- a wider stance;
- faster servos.

A learned step (path step 3) would meet the same three limits on this body.

Path step 4 was then measured: [DD-011](DD-011-what-if-bodies-for-a-step.md). No body change tried gets the step
to half.

## A proposed done line for SIM-30

> One scripted step catches a push that standing still and every ankle-and-hip response do not survive, on at least
> half of the unseen seeds where standing still falls; then a learned policy does the same. Honest lines say what was
> scripted, what was learned, and which figure and servos it used.

The spike's 1 of 6 is below that. Seed 10, the slowest fall, is caught, which fits the plan: give the step time first.
Path step 1 (above) is below it too: 4 to 6 of 27.

## What is not claimed

- The servos 4 times faster are a what-if, not a part. The MG996R figures are still FP-90's typical ones.
- Six seeds is few. They are all the fatal pushes in seeds 1 to 15; more seeds come with the real test.
- The scripted steps were a small grid, not a designed step: they show how far crude gets, not how far stepping can.
- FP-101's step is one family: one step, triggered by the capture point. It does not cover a step planned before
  the kick, more than one step, or a body changed to step. Its "can't" is for this figure and this family.
