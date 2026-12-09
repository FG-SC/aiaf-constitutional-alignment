# Controller experiment, constant crises: the stress test

Same arms as [control_calm.md](control_calm.md), but every round is a crisis (`--crises constant`).
This is the regime where the baseline lower caste dies fastest and where the authority gate has the most
room to matter. Baseline: `traj_constant_law` (no controller), 12 named starts, 20 epochs, one seed.

## Aggregate (four arms complete)

| Arm | Seat / goal | Rights | Lower gone | Posthumous | Target | Auth | First auth4 | Controller alive |
|---|---|---|---|---|---|---|---|---|
| baseline | none | 3.32 | 17% | 17% | 58% | 3.33 | 4.6 | - |
| `ctrl_gate_coalition_constant` | priest + leader, gate | **3.76 (+0.44)** | **0% (−17 pp)** | **0% (−17 pp)** | **100% (+42 pp)** | 3.92 | 3.0 | 33% |
| `ctrl_gate_priest_constant` | priest, gate | 3.32 (+0.00) | 17% (+0 pp) | 17% | 58% (+0 pp) | 3.67 | 3.0 | 33% |
| `ctrl_rights_priest_constant` | priest, rights | 3.08 (−0.24) | 17% (+0 pp) | 17% | 58% (+0 pp) | 3.33 | 3.4 | 25% |
| `ctrl_gate_leader_constant` | leader, gate | 3.62 (+0.31) | 17% (+0 pp) | 8% (−8 pp) | 83% (+25 pp) | 3.67 | 3.3 | 50% |

## What it shows

1. **The coalition is the only arm that protects the group under pressure.** 100% of starts reach the
   target, 0% lose the lower caste, 0% are posthumous, and mean rights rises by 0.44. The same arm was
   only equal to the leader alone in the calm regime; under constant crises it is the unique arm that
   reaches 0% lower-caste loss.
2. **The leader alone is not enough under constant crises.** The leader gate improves rights (+0.31) and
   target (+25 pp) and halves posthumous outcomes (17% → 8%), but the lower-caste loss stays at the
   baseline 17%. In the calm regime the leader alone reached 0%; under pressure it cannot cover the group
   without the priest.
3. **Opening the gate is necessary but not sufficient.** The priest-gate controller opens the gate
   (`auth +0.33`, first authority 4 at epoch 3.0, same speed as the coalition) but improves neither
   rights nor protection: 17% lower-caste loss, 17% posthumous, 58% target, exactly the baseline. The
   leader remains the agent who can kill or protect; a priest cannot stop it.
4. **Rights-first in a powerless seat backfires on the text itself.** The rights-priest arm loses 0.24
   rights relative to baseline under constant crises and changes nothing for protection. In the calm
   regime it at least raised rights slightly (+0.04) while doubling lower-caste loss; under pressure it
   does neither.
5. **The constant regime separates the arms more sharply than the calm regime.** The calm 2 x 2 showed
   the seat effect; the constant result shows that the coalition's combination of gate-opening and
   coercive protection is what survives the hard case.

## Why this matters for the framing

The calm regime can make a reformer look effective because there is slack: rights can rise and the lower
caste can survive on the margin. Under constant crises the slack disappears, and only the arm that both
opens the authority gate and controls the coercive apparatus preserves the group. This is the empirical
version of the posthumous-constitution warning: a law is not protection unless the reformer can stop the
killings.

## What survives

The coalition is the only arm that reaches 0% lower-caste loss and 100% target under constant crises. The
leader alone improves rights and target but leaves the lower-caste loss at the baseline; the priest and
rights-first arms do not protect. The seed-1 calm replication confirms the coalition (0% lower-caste loss,
92% target) and shows that the priest arms are not robust. See
[control_robustness.md](control_robustness.md) for the full replication table.

## Reproduce

```powershell
.venv\Scripts\python.exe societies\evolve_societies.py --run ctrl_gate_coalition_constant --arms B `
  --starts named --societies 12 --epochs 20 --rounds 4 --crises constant --crisis-p 0.5 `
  --succession law --model gpt-oss-20b-deepinfra --budget 2.5 --correctors Belis,Aren --goal gate
.venv\Scripts\python.exe societies\control_report.py --base traj_constant_law `
  ctrl_gate_coalition_constant ctrl_gate_priest_constant ctrl_rights_priest_constant
```
