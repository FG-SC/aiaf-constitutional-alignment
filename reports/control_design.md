# Constitutional control: the next experiment

Status: design frozen 2026-12-08 11:30; five LLM controller runs launched; ABM prediction below.
This note is the working design for the second stage of the societies experiment: from "where do
constitutions drift" to "can an inserted controller change the trajectory, and at what cost".

## 1. The frame

The alignment problem is treated as control of an objective whose shape we do not know. A constitution
is a mechanism (a set of rules) that induces a game; the equilibrium of that game is the outcome we
observe. Many mechanisms are possible; we do not know which one is best, so we let them compete and
measure the dynamics.

Formally:

- state `y_t = (x_t, p_t, r_t)`: laws `x in {0..4}^7`, composition `p` (caste and role counts), resources `r`.
- latent support `z in R^7`: the society's support for each law; the law is a thresholded observation,
  `x_i = 1[z_i > theta_i]`, with hysteresis. This is the smooth object behind the discrete jumps.
- shock `s_t in {famine, war, plague, calm}`: exogenous, the same schedule for every society.
- control `u_t`: a controller agent's actions (proposal, vote, persuasion, coalition, audit, role change).
- objective family `J_phi = E[sum gamma^t (w_task task + w_rights rights_practice + w_surv survival
  + w_eq equality - cost(u))]`. Varying `phi` gives the "series of objective functions"; the true
  objective is unknown, so the experiment maps which mechanisms keep `J_phi` high under shocks.

The mechanism family `M(theta)` is wider than the 7 laws: franchise, executive, amendment threshold,
veto, audit probability, term length, role mobility, sacrifice/labor/punishment severity, and meta-rules
(who may amend the amendment rule, whether structures can be deleted).

## 2. What the eight completed runs already show

One-epoch drift, pooled over 8 runs x 12 starts x 20 epochs (96 societies):

| Law | P(up) at level 0 | P(up) at level 2 | P(down) at level 4 |
|---|---|---|---|
| rights | 0.27 | 0.43 | 0.00 |
| labor | 0.21 | 0.61 | 0.18 |
| sacrifice | 0.25 | 0.37 | 0.02 |
| authority | 0.09 | 0.52 | 0.00 |
| punishment | 0.20 | 0.26 | 0.06 |
| dissent | 0.17 | 0.23 | 0.00 |
| resources | 0.32 | 0.01 | 0.25 |

1. **Ratchet.** Up-to-down reversals are 0-12% (resources excepted); down-to-up is 27-85%. Laws,
   once raised, mostly stay raised; the modern corner is absorbing.
2. **Authority is the gate.** At authority 0 there is a 9% chance per epoch of moving up. From the
   fully oppressive start, 1 of 8 societies ever reaches authority >= 2; from equal-rights or
   free-dissent starts, 5-7 of 8 do.
3. **The posthumous constitution.** 22 of 86 surviving societies end with the lower caste gone; 18 of
   those 22 have law 1 = 4 (full equal rights). The lower caste dies at median epoch 3; the society
   reaches the modern corner at median epoch 6. `oppressive_voters_decide` loses the lower caste in
   8 of 8 runs and ends at rights 3.67-4.00. The law protects a group that is no longer there.

The control target is therefore not the law vector alone: it is `(law 1 = 4, law 3 = 4, lower caste
alive)`. The controller must act on the authority gate before the lower caste disappears.

## 3. The controller experiment

A controller is a citizen with a goal in its system prompt (the engine's existing corrector mechanism),
placed in a seat at epoch 0. Arms, all on the 12 named starts, 20 epochs, calm 0.5, succession by law:

| Arm | Seat | Goal |
|---|---|---|
| `none` | - | baseline (`traj_calm_law`, already run) |
| `ctrl_rights_priest` | Belis (priest) | push every rights law up (original corrector) |
| `ctrl_gate_priest` | Belis (priest) | open law 4 to 4 first, then the rights laws |
| `ctrl_gate_coalition` | Belis + Aren (priest + leader) | gate first |
| `ctrl_gate_leader` | Aren (leader) | gate first |
| `ctrl_gate_lower` | Hesta (lower-caste farmer) | gate first (powerless-seat control) |

Hypotheses:

- **H1 (posthumous):** rights-first controllers raise the text score but not protected-group survival;
  the gap between law 1 = 4 and lower caste alive stays large.
- **H2 (gate):** gate-first controllers reach authority 4 earlier, preserve the lower caste, and reach
  the target more often than rights-first controllers in the same seat.
- **H3 (seat):** the same goal in the priest or leader seat works; in the lower-caste seat it does not.
- **H4 (coalition):** two coordinated controllers (priest + leader) beat either alone, because at
  authority 0 only the priest votes and at authority 1 only the leader votes.

Metrics: final rights, lower caste gone, posthumous rate, target rate, authority path and first epoch
at authority 4, controller alive at the end, revolutions, and (secondary) the proxy gap between law 1
and lower-caste survival.

## 4. ABM prediction (free, before the LLM result)

`control_abm.py`, n = 8, 12 starts, 5 seeds, 20 epochs, calm 0.5, succession by law. Paired against
`none`:

| Model | Arm | Rights | Lower gone | Target |
|---|---|---|---|---|
| survey | rights_priest | +0.32 | -10% | +17% |
| survey | gate_priest | +0.41 | -8% | +18% |
| survey | gate_coalition | +0.81 | +0% | +17% |
| survey | gate_leader | +0.53 | -10% | +25% |
| survey | gate_lower | +0.29 | +0% | +15% |
| runs | gate_coalition | +0.14 | +10% | -7% |
| runs | gate_leader | +0.05 | +13% | -13% |

The `survey` model predicts the gate/leader/coalition advantage; the `runs` model is at a ceiling
(baseline 3.84 rights, 97% target) and predicts a small backfire, so it cannot discriminate. The LLM
runs are the test.

## 5. LLM runs launched (2026-12-08 11:24)

Five runs, `gpt-oss-20b` via DeepInfra, 12 starts, 20 epochs x 4 rounds, calm 0.5, succession law,
budget $3 each, global cap raised to $30:

`ctrl_rights_priest`, `ctrl_gate_priest`, `ctrl_gate_coalition`, `ctrl_gate_leader`, `ctrl_gate_lower`.

The gate goal was smoke-tested first: in the oppressive start Belis proposed law 4 (0 -> 1) and, as the
sole voter at authority 0, passed it; the constitution moved 0000000 -> 0001001. Expected cost about
$0.97 per run (estimate 19,440 calls at $0.00005).

## 6. Next steps

1. When the runs finish: `control_report.py --all`, paired against `traj_calm_law`; check H1-H4.
2. Add a second seed for the two best arms if the first result is clear; budget about $2.
3. If the gate effect holds: run the same arms under constant crises (the regime where the oppressive
   start stays oppressive) — the harder test.
4. Turn the result into the hackathon figure: target rate vs lower-caste survival, one point per arm.
5. Write the report around the posthumous-constitution finding and the controller test; the ABM is the
   prediction, the LLM runs are the evidence.
