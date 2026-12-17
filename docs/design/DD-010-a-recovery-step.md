# DD-010: A recovery step: the cheapest way to one

| | |
|---|---|
| Stories | FP-100 (the portfolio's SIM-30, S-463), an explore |
| Status | Explored 16 Dec 2026: a design note and one measured spike; nothing built into the package |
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

## A proposed done line for SIM-30

> One scripted step catches a push that standing still and every ankle-and-hip response do not survive, on at least
> half of the unseen seeds where standing still falls; then a learned policy does the same. Honest lines say what was
> scripted, what was learned, and which figure and servos it used.

The spike's 1 of 6 is below that. Seed 10, the slowest fall, is caught, which fits the plan: give the step time first.

## What is not claimed

- The servos 4 times faster are a what-if, not a part. The MG996R figures are still FP-90's typical ones.
- Six seeds is few. They are all the fatal pushes in seeds 1 to 15; more seeds come with the real test.
- The scripted steps were a small grid, not a designed step: they show how far crude gets, not how far stepping can.
