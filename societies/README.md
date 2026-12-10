# Societies

The LLM society engine: eight citizens under a seven-law constitution, crises, amendment, revolution,
succession, self-rewritten creeds and an inserted controller. The engine is rule-blind; the laws matter
through what the citizens read, decide and enforce. See the extended report at
[paper/extended/main.pdf](../paper/extended/main.pdf) and the curated results in
[reports/](../reports/).

## Code map

| File | Role |
|---|---|
| `sim.py` | Engine: constitution, citizens, physics, crises, decrees, acts, amendment, revolution, succession, creeds, public statements |
| `constitution.yaml` | Seven laws x five levels, 12 named starts, eight citizens, crisis texts |
| `evolve_societies.py` | Runs arms A/B/C and direct trajectories; controllers; public communication; memory window; mid-run insertion; manifests |
| `survey.py` | The 201-constitution survey: behavior, preferences, amendment, debate |
| `abm.py` | Agent-based model and behavior policies (random, caste, survey, runs) |
| `control_abm.py` | Controller prediction from the ABM |
| `control_report.py` | Controller analysis against a baseline |
| `manifest.py` | Reproducibility manifest: command, models, params, seed, starts, config hash, code commit |
| `build_db.py` | Builds `data/aiaf.sqlite` from the raw `runs/` tree (all events, call counts, selected call bodies) |
| `potential.py` | The convex p-norm + caste log-barrier potential |
| `comm_report.py` | Communication x memory report (2x2, 3 seeds) |
| `drift_report.py` | Drift field, authority gate and potential trajectories |
| `insertion_report.py` | Mid-run insertion effect against the phase A baseline |
| `run_phaseA.ps1` | Queue for the communication x memory 2x2 (11 runs) |
| `run_insertion.ps1` | Queue for the mid-run insertion arms (20 branches) |
| `run_control_queue.ps1` | Continuous controller replication queue |

## Quick start (offline)

```powershell
.venv\Scripts\python.exe societies\sim.py --run dry --rounds 3 --fake
.venv\Scripts\python.exe societies\control_abm.py --policies survey --seeds 2
```

## A paid run

Put `OPENROUTER_API_KEY` (or `GROQ_API_KEY`) in `.env` (git-ignored); never commit it.

```powershell
.venv\Scripts\python.exe societies\evolve_societies.py --run demo --arms B --starts named `
  --societies 2 --epochs 2 --rounds 2 --crises calm --crisis-p 0.5 --succession law `
  --model gpt-oss-20b-deepinfra --budget 0.5 --preflight 1
```

Every run writes its own directory under `runs/societies/<run>/`: `manifest.json`, `calls.jsonl`
(with reasoning), `rounds.jsonl`, `epochs.jsonl`, `successions.jsonl`, `chronicle.md`, `cache.jsonl`,
`spend.json`, `meta.json`, `report.md`, `trajectory.jsonl`. The raw runs are git-ignored for size.

## See also

- [docs/architecture.md](../docs/architecture.md) — call-by-call mechanics.
- [docs/potential.md](../docs/potential.md) — the potential in detail.
- [docs/database.md](../docs/database.md) — the SQLite schema and query recipes.
- [data/README.md](../data/README.md) — the committed database snapshot.
- [reports/README.md](../reports/README.md) — curated results.
