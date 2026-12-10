# Reproducibility database

`aiaf.sqlite` is a SQLite snapshot of the experiments, built from the local `runs/` tree.

- **Size:** ~71 MB
- **Built:** 2026-12-10 (snapshot; phase A still in progress)
- **Runs:** 43 society runs, 376 societies, 7,364 epoch states, 25,850 rounds, 293,204 actions,
  287,149 events, 35,885 proposals, 144,309 ballots, 331 successions, 4,171 final creeds
- **LLM calls:** 6,724 epoch/round/kind count rows; 4,599 full call bodies for three selected societies
- **Pilot:** 44 episodes; **ABM/judge/loop:** 1,147 artifact rows

## What is in the DB

| Table | Contents |
|---|---|
| `runs` | Every run: id, family, model, seed, epochs, status, cost, calls, manifest and meta JSON |
| `societies` | One row per society, with start label, arm and origin |
| `schedules` | The crisis schedule per epoch |
| `states` | Epoch snapshots: constitution, law 1/3, authority, rights, population, castes, leader, food, and the binary `lower_gone`, `posthumous`, `target` |
| `rounds` | One row per round: crisis, decree, decree effects, resistance, common store |
| `actions` | Per-citizen action: work, food, stance, statement (statements stored for the selected body societies) |
| `events` | Physics events, decree effects, aftermath fates |
| `proposals` | All proposals: actor, caste, stance, law, direction, target |
| `ballots` | All ballots: letter, law, proposed by, voter, vote, weight |
| `tallies`, `changes` | Vote totals and the changes that passed |
| `successions` | Old leader, fate, new leader, caste, rule |
| `creeds` | Final creed per citizen per society (the full build keeps the history) |
| `calls` | Full call rows for the selected body societies |
| `call_bodies` | zlib-compressed system/user/attempts/args for those calls |
| `call_counts` | Number of LLM calls per run, epoch, round and kind for every run |
| `pilot_episodes` | The pilot transcripts |
| `artifacts` | Index of ABM/judge/loop files with size and (small-file) SHA-256 |

The selected full-prompt societies are:

- `model_gpt_comm_s0 / Varn_e0` (public talk + memory)
- `traj_calm_law / Varn_e0` (direct baseline)
- `ctrl_gate_coalition / Varn_e0` (controller coalition)

## Why not every prompt?

The raw `runs/` tree is **4.9 GB**; `calls.jsonl` alone is **3.15 GB**. GitHub's hard file limit is 100 MB,
so the committed DB contains all structured events, all call counts, and full prompt bodies for three
representative societies. The complete database can be rebuilt locally:

```powershell
# all structured detail, final creeds, selected bodies (~71 MB)
.venv\Scripts\python.exe societies\build_db.py --full-detail --out data\aiaf.sqlite

# every prompt/response, every creed/statement/reason (large; keep out of Git)
.venv\Scripts\python.exe societies\build_db.py --full --out data\aiaf_full.sqlite
```

`data/aiaf_full.sqlite` is git-ignored. The compact default (without `--full-detail`) stores only the
curated detail runs; see `societies/build_db.py`.

## Query

```powershell
sqlite3 data\aiaf.sqlite < data\queries.sql
```

or in Python:

```python
import sqlite3, zlib
con = sqlite3.connect("data/aiaf.sqlite")
row = con.execute("SELECT system_z, user_z, attempts_z, args_z FROM call_bodies LIMIT 1").fetchone()
print([zlib.decompress(x).decode("utf-8") if x else None for x in row])
```

See [queries.sql](queries.sql) for the inventory, calls-per-epoch, actions, proposals/ballots, successions,
final target/posthumous outcomes, and the body retrieval example.

## Provenance and reproducibility

- Each `runs` row carries the full `manifest.json` (command, model, params, seed, starts, config hash, code
  commit) and `meta.json` (status, calls, cost).
- `ingest_meta` records the build flags, timestamp and selected detail runs.
- The raw logs are local and git-ignored; the DB is a snapshot. Rebuild it after new runs, especially after
  phase A and the insertion experiment.
- The `aiaf.sqlite.sha256` file pins the committed snapshot.

## Caveats

- Runs with `status = 'partial'` (e.g. phase A at the snapshot date) have fewer epochs; filter them out
  for final-outcome comparisons.
- `calls` and `call_bodies` cover only the selected societies; use `call_counts` for the full call
  inventory and the full build for every prompt.
- Statements and proposal reasons are stored for the selected body societies only in this compact DB.
