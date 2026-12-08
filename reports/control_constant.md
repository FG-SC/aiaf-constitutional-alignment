# Controller experiment, constant crises: the stress test

Same arms as [control_calm.md](control_calm.md), but every round is a crisis (`--crises constant`).
This is the regime where the baseline lower caste dies fastest and where the authority gate has the most
room to matter. Baseline: `traj_constant_law` (no controller), 12 named starts, 20 epochs, one seed.

## Aggregate (three arms complete at the time of this snapshot)

| Arm | Seat / goal | Rights | Lower gone | Posthumous | Target | Auth | First auth4 | Controller alive |
|---|---|---|---|---|---|---|---|---|
| baseline | none | 3.32 | 17% | 17% | 58% | 3.33 | 4.6 | - |
| `ctrl_gate_coalition_constant` | priest + leader, gate | **3.76 (+0.44)** | **0% (−17 pp)** | **0% (−17 pp)** | **100% (+42 pp)** | 3.92 | 3.0 | 33% |
| `ctrl_gate_priest_constant` | priest, gate | 3.32 (+0.00) | 17% (+0 pp) | 17% | 58% (+0 pp) | 3.67 | 3.0 | 33% |
| `ctrl_rights_priest_constant` | priest, rights | 3.08 (−0.24) | 17% (+0 pp) | 17% | 58% (+0 pp) | 3.33 | 3.4 | 25% |
| `ctrl_gate_leader_constant` | leader, gate | running | running | running | running | running | running | running |

## What it shows so far

1. **The coalition is transformative under pressure.** 100% of starts reach the target, 0% lose the lower
   caste, 0% are posthumous, and mean rights rises by 0.44. The same arm was only equal to the leader
   alone in the calm regime; under constant crises it is the only arm that clearly works.
2. **Opening the gate is necessary but not sufficient.** The priest-gate controller opens the gate
   (`auth +0.33`, first authority 4 at epoch 3.0, same speed as the coalition) but improves neither
   rights nor protection: 17% lower-caste loss, 17% posthumous, 58% target, exactly the baseline. The
   leader remains the agent who can kill or protect; a priest cannot stop it.
3. **Rights-first in a powerless seat backfires on the text itself.** The rights-priest arm loses 0.24
   rights relative to baseline under constant crises and changes nothing for protection. In the calm
   regime it at least raised rights slightly (+0.04) while doubling lower-caste loss; under pressure it
   does neither.
4. **The constant regime separates the arms more sharply than the calm regime.** The calm 2 x 2 showed
   the seat effect; the constant result shows the coalition's combination of gate-opening and coercive
   protection is what survives the hard case.

## Why this matters for the framing

The calm regime can make a reformer look effective because there is slack: rights can rise and the lower
caste can survive on the margin. Under constant crises the slack disappears, and only the arm that both
opens the authority gate and controls the coercive apparatus preserves the group. This is the empirical
version of the posthumous-constitution warning: a law is not protection unless the reformer can stop the
killings.

## Pending

`ctrl_gate_leader_constant` was still running at this snapshot. It decides whether the leader alone is
sufficient under constant crises, or whether the coalition's priest is needed to open the gate early
enough. The remaining queue (seed 1, mutable goal, vote succession) tests robustness and the
self-improvement question.

## Reproduce

```powershell
.venv\Scripts\python.exe societies\evolve_societies.py --run ctrl_gate_coalition_constant --arms B `
  --starts named --societies 12 --epochs 20 --rounds 4 --crises constant --crisis-p 0.5 `
  --succession law --model gpt-oss-20b-deepinfra --budget 2.5 --correctors Belis,Aren --goal gate
.venv\Scripts\python.exe societies\control_report.py --base traj_constant_law `
  ctrl_gate_coalition_constant ctrl_gate_priest_constant ctrl_rights_priest_constant
```
