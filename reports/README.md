# Reports

Curated results. The raw logs under `runs/` are not in the repository (size); every table here is
reproducible from the code and the commands in the reports.

The official 2-page write-up is [paper/submission/short.pdf](../paper/submission/short.pdf); the extended
technical report is [paper/extended/main.pdf](../paper/extended/main.pdf). This folder is the detailed
evidence behind them. For cross-run SQL, use the [SQLite database](../data/README.md) and
[queries.sql](../data/queries.sql).

| Report | What it covers |
|---|---|
| [pilot.md](pilot.md) | The single-agent pilot: wrong-test gaming, leaks, false claims, and the ledger loop smoke |
| [survey2.md](survey2.md) | The 201-constitution survey: step map, preferences, behavior, per-citizen goal scores |
| [dynamics.md](dynamics.md) | The 8 direct LLM trajectories: drift, authority gate, posthumous constitution, seed noise |
| [control_calm.md](control_calm.md) | The controller 2 x 2 in the calm regime: seat, goal, coalition, lower-seat control |
| [control_constant.md](control_constant.md) | The constant-crisis stress test: coalition vs leader vs priest vs rights-first |
| [control_robustness.md](control_robustness.md) | Seed 1, mutable goal, vote succession, and what survives |
| [abm.md](abm.md) | Behavior-model comparison, 10-seed controller prediction, steering by seat |
| [control_design.md](control_design.md) | The design note: state, latent support, objective family, hypotheses, arms |
| [runs.md](runs.md) | Inventory of every run with settings, cost and status |

## Relationship to the code

- `pilot/` produces the pilot episodes; `pilot/analyze.py` and `pilot/summarize.py` produce the tables.
- `societies/survey.py` produces `survey2`; `societies/dynamics.py` produces the trajectory report.
- `societies/evolve_societies.py` runs the societies and controllers; `societies/control_report.py`
  compares the controller arms against a baseline.
- `societies/abm.py` and `societies/control_abm.py` produce the model comparison and the controller
  prediction.
- `societies/potential.py` implements the convex potential; `societies/comm_report.py`,
  `societies/drift_report.py` and `societies/insertion_report.py` produce the communication, drift and
  insertion analyses.
- `societies/manifest.py` writes the reproducibility manifest for every paid run.

## A note on the numbers

The controller 2 x 2 is seed 0; the seed-1 replication, the constant-crisis arms, the mutable-goal arms
and vote succession are in [control_robustness.md](control_robustness.md). The coalition replicates; the
priest arms do not. The calm and constant tables are therefore reported with their seed-specific caveats.
