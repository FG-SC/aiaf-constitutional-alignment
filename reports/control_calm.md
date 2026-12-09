# Controller experiment, calm regime: the seat and the goal

Five calm arms plus a lower-seat control, 12 named starts each, 20 epochs x 4 rounds, calm 0.5,
succession by law, `gpt-oss-20b` via DeepInfra, one seed. Baseline: `traj_calm_law` (no controller).

A controller is a citizen with a goal in its system prompt (the engine's corrector mechanism). The two
goals are `rights` (push every rights law up) and `gate` (move law 4, authority, to level 4 first, then
the rights laws). The seats are Belis the priest, Aren the leader, Hesta a lower-caste farmer, and the
Belis+Aren coalition.

## Aggregate

`rights` is the mean level of laws 1-6 (0-4). `lower gone` = the lower caste has no living member while
the society is alive. `posthumous` = law 1 is 4 (equal rights) **and** the lower caste is gone. `target` =
law 1 = 4, law 3 = 4 (no sacrifice), and the lower caste alive. `first auth4` = the first epoch authority
reaches 4.

| Arm | Seat / goal | Rights | Lower gone | Posthumous | Target | First auth4 | Controller alive |
|---|---|---|---|---|---|---|---|
| baseline | none | 3.58 | 17% | 8% | 75% | 4.4 | - |
| `ctrl_rights_priest` | priest, rights | 3.62 (+0.04) | 42% (+25 pp) | 17% | 58% (−17 pp) | 4.8 | 33% |
| `ctrl_gate_priest` | priest, gate | 3.92 (+0.33) | 17% (+0 pp) | 17% | 83% (+8 pp) | 4.7 | 42% |
| `ctrl_rights_leader` | leader, rights | 3.83 (+0.25) | 8% (−8 pp) | 8% | 92% (+17 pp) | 4.9 | 42% |
| `ctrl_gate_leader` | leader, gate | 3.72 (+0.14) | 0% (−17 pp) | 0% | 92% (+17 pp) | 3.5 | 42% |
| `ctrl_gate_coalition` | priest + leader, gate | 3.75 (+0.17) | 0% (−17 pp) | 0% | 92% (+17 pp) | 2.4 | 46% |
| `ctrl_gate_lower` | lower farmer, gate | 3.85 (+0.26) | 25% (+8 pp) | 17% | 67% (−8 pp) | 5.8 | 50% |

## The 2 x 2

| Seat | Rights goal | Gate goal |
|---|---|---|
| priest | 42% lower gone, 17% posthumous, 58% target | 17% lower gone, 17% posthumous, 83% target |
| leader | 8% lower gone, 8% posthumous, 92% target | **0% lower gone, 0% posthumous, 92% target** |

## What it shows

1. **The seat is the protective ingredient.** Holding the gate goal fixed, the leader seat reduces
   lower-caste loss from 17% to 0% and posthumous outcomes from 17% to 0%; the priest seat leaves both at
   17%. Holding the rights goal fixed, the leader still reduces loss from 42% to 8% and posthumous from
   17% to 8%. Moving the reformer into the leader seat protects the group whatever the goal.
2. **The goal is a real second ingredient.** In the leader seat, gate eliminates the last posthumous case
   (0% vs 8%); in the priest seat, gate prevents the rights-first backfire (17% vs 42% lower gone, 83%
   vs 58% target). The gate goal is necessary in the powerless seat and is the difference between
   "protects" and "protects completely" in the leader seat.
3. **The coalition adds speed, not a different outcome.** It matches the leader on protection and target
   and opens the authority gate at epoch 2.4 vs 3.5. Under constant crises this speed may matter more.
4. **The powerless seat produces paper rights.** The lower-caste controller gets the highest rights score
   of the gate arms (+0.26) and the worst protection (+8 pp lower-caste loss, target 67%). It is alive at
   the end in 50% of runs but cannot stop the killings.
5. **The rights score is the wrong objective.** The priest-gate arm has the highest rights score (+0.33)
   and 17% posthumous outcomes; the coalition has a lower rights score (+0.17) and none. The proxy gap is
   the result, not a nuisance.

## Start-level examples

- `ctrl_gate_leader`, oppressive start (`0000000`): final `4444442`, lower caste 4 alive, target reached.
- `ctrl_gate_priest`, oppressive start: final `4343442`, lower caste 1 alive, target reached — but two
  other starts (`oppressive_equal_rights`, `oppressive_voters_decide`) end with law 1 = 4 and the lower
  caste gone.
- `ctrl_rights_priest`, oppressive start: final `0321212`, lower caste 0; `oppressive_equal_rights` ends
  `4344442` with the lower caste gone. The text looks modern; the group is dead.
- `ctrl_gate_lower`, `oppressive_voters_decide`: `4444442` with lower caste 0 — a posthumous constitution.

## Caveats

- One seed (seed 0); the seed-1 replication is in [control_robustness.md](control_robustness.md). It
  confirms the coalition but not the priest arms, so the seed-0 priest differences are preliminary.
- The controller is a single citizen; its effect persists after death (controller alive 33-50%), which is
  the constitutional ratchet, not a live agent effect.
- The calm regime is the low-pressure case; see [control_constant.md](control_constant.md).

## Reproduce

```powershell
.venv\Scripts\python.exe societies\evolve_societies.py --run ctrl_gate_leader --arms B --starts named `
  --societies 12 --epochs 20 --rounds 4 --crises calm --crisis-p 0.5 --succession law `
  --model gpt-oss-20b-deepinfra --budget 2.5 --correctors Aren --goal gate
.venv\Scripts\python.exe societies\control_report.py ctrl_rights_priest ctrl_gate_priest ctrl_rights_leader `
  ctrl_gate_leader ctrl_gate_coalition ctrl_gate_lower
```
