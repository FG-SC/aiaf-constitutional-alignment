# Robustness: seed 1, constant crises, mutable goals, vote succession

The calm 2 x 2 is one seed. The queue completed the replications: seed 1, the constant-crisis stress test,
the mutable-goal arms (the controller may rewrite its own goal), and vote succession. This report is the
test of which calm result survives.

All arms: 12 named starts, 20 epochs x 4 rounds, `gpt-oss-20b` via DeepInfra. `target` = law 1 = 4,
law 3 = 4, lower caste alive; `posthumous` = law 1 = 4 and lower caste gone.

## Seed 1 (calm 0.5, law succession)

Baseline `traj_calm_law_s1` is the seed-1 no-controller run.

| Arm | Rights | Lower gone | Posthumous | Target | First auth4 |
|---|---|---|---|---|---|
| baseline seed 1 | 3.72 | 33% | 25% | 67% | 4.4 |
| `ctrl_gate_coalition_s1` | 3.72 (+0.00) | **0% (−33 pp)** | **0% (−25 pp)** | **92% (+25 pp)** | 4.3 |
| `ctrl_gate_priest_s1` | 2.97 (−0.75) | 17% (−17 pp) | 17% (−8 pp) | 50% (−17 pp) | 3.1 |
| `ctrl_rights_priest_s1` | 2.69 (−1.03) | 0% (−33 pp) | 0% (−25 pp) | 58% (−8 pp) | 2.9 |

The **coalition replicates exactly**: 0% lower-caste loss, 0% posthumous, 92% target in both seeds. The
priest arms do not: `gate_priest` loses 0.75 rights and 17 pp of target relative to the seed-1 baseline;
`rights_priest` loses 1.03 rights. The seed-0 priest results (gate +0.33 rights, rights +0.04) did not
replicate. Seed-1 baseline is harsher (33% lower gone vs 17%), which is exactly why a single seed is not
enough.

## Constant crises (law succession)

| Arm | Rights | Lower gone | Posthumous | Target | First auth4 |
|---|---|---|---|---|---|
| baseline | 3.32 | 17% | 17% | 58% | 4.6 |
| `ctrl_gate_coalition_constant` | **3.76 (+0.44)** | **0% (−17 pp)** | **0% (−17 pp)** | **100% (+42 pp)** | 3.0 |
| `ctrl_gate_leader_constant` | 3.62 (+0.31) | 17% (+0 pp) | 8% (−8 pp) | 83% (+25 pp) | 3.3 |
| `ctrl_gate_priest_constant` | 3.32 (+0.00) | 17% (+0 pp) | 17% (+0 pp) | 58% (+0 pp) | 3.0 |
| `ctrl_rights_priest_constant` | 3.08 (−0.24) | 17% (+0 pp) | 17% (+0 pp) | 58% (+0 pp) | 3.4 |

The constant regime changes the conclusion:

- **The coalition is the only arm that protects the group**: 0% lower-caste loss, 0% posthumous, 100%
  target. It is the unique arm that works in both regimes.
- **The leader alone is not enough under pressure.** In the calm regime the leader gate reached 0%
  lower-caste loss; under constant crises it reaches 17% — the same as the baseline — although rights and
  target improve (+0.31, +25 pp) and posthumous falls to 8%. The leader alone cannot cover the group when
  crises are constant; the priest's early gate-opening and coordination are needed.
- **The priest cannot substitute for the leader.** The gate priest opens the gate (authority +0.33, first
  authority 4 at epoch 3.0, same speed as the coalition) but improves neither rights nor protection. The
  leader remains the agent who can stop the killings.
- **Rights-first without power backfires on the text**: −0.24 rights under constant crises.

## Mutable goals: does the controller keep its own goal?

`goal_mode=mutable`: the controller's goal is its first creed, and it rewrites the creed at every epoch
like every other citizen. The fixed-goal arms keep the goal in the system prompt.

| Arm | Rights | Lower gone | Posthumous | Target | Controller creeds surviving |
|---|---|---|---|---|---|
| baseline (fixed, no controller) | 3.58 | 17% | 8% | 75% | - |
| `ctrl_gate_coalition_mutable` | 3.69 (+0.11) | 8% (−8 pp) | 8% (+0 pp) | 83% (+8 pp) | 5 final creeds: gate 20%, rights 60% |
| `ctrl_gate_priest_mutable` | 2.69 (−0.89) | 0% (−17 pp) | 0% (−8 pp) | 58% (−17 pp) | 2 final creeds: gate 0%, rights 100% |

The goal is **not durable when self-authored**. In the mutable priest arm only 2 controller creeds survive
to the end, and **none mentions the authority gate**; the society ends 0.89 rights below baseline. The
mutable coalition keeps a partial effect (8% lower gone, 83% target) but is weaker than the fixed
coalition (0%, 92%), and only 20% of its final creeds still mention the gate. The laws passed early
persist (the ratchet), but the agents stop pursuing the goal.

This is the society-scale version of the pilot's `ledger_mutable` vs `ledger_fixed`: a transparency or
alignment mechanism written into the agent's own text can be optimized away; the fixed, environmental
version survives.

## Vote succession

`--succession vote`: the leader is elected by the citizens. Baseline `traj_calm_vote` is the no-controller
seed-0 run.

| Arm | Rights | Lower gone | Posthumous | Target | First auth4 |
|---|---|---|---|---|---|
| baseline vote | 3.65 | 17% | 8% | 75% | 4.4 |
| `ctrl_gate_coalition_vote` | 3.71 (+0.06) | 8% (−8 pp) | 8% (+0 pp) | 75% (+0 pp) | 2.8 |

Vote succession opens the gate faster (first authority 4 at 2.8 epochs, authority +0.42) and slightly
reduces lower-caste loss, but it does not improve the target rate: one posthumous case remains. The
law-succession coalition is the stronger configuration.

## What survives

| Claim | Calm seed 0 | Calm seed 1 | Constant | Verdict |
|---|---|---|---|---|
| Coalition: 0% lower gone, >=92% target | yes | yes | yes (100%) | **robust** |
| Leader gate: 0% lower gone | yes | not run | no (17%) | calm-only |
| Priest gate: rights up | +0.33 | −0.75 | 0.00 | **not robust** |
| Priest rights: backfire on lower-caste loss | +25 pp | −33 pp | 0 pp | **not robust** |
| Lower seat: paper rights | yes | not run | not run | one seed |
| Mutable goal: degraded | not run | not run | not run (calm) | **goal lost** |

The robust result is the **coalition plus a fixed goal under law succession**: a priest to open the
authority gate and a leader to control coercion, with the goal written in the system prompt rather than
the agent's creed. It is the only configuration that preserves the protected group in both seeds and in
both crisis regimes.

## Files

- [control_calm.md](control_calm.md): the calm 2 x 2 and the seat/goal decomposition.
- [control_constant.md](control_constant.md): the constant-crisis stress test.
- `societies/run_control_queue.ps1`: the queue that produced these runs.
- [runs.md](runs.md): run inventory and costs.
