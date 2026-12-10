# Database

`data/aiaf.sqlite` is the SQLite snapshot for querying and reproducing the experiments. It is built from
the local `runs/` tree by `societies/build_db.py`; `data/README.md` has the current counts and the query
cookbook.

## Why a database

The raw logs are JSONL in per-run, per-society folders. That is good for replay (the engine writes and
reads it directly) but bad for cross-run questions. The database normalises the same data:

- runs, societies and epoch snapshots;
- rounds, decrees and per-citizen actions;
- physics/decree/aftermath events;
- proposals, ballots, tallies and changes;
- successions and creeds;
- LLM call counts per run/epoch/round/kind, plus full prompt bodies for three selected societies;
- pilot episodes and an artifact index for ABM/judge/loop files.

The database **does not replace** the manifests or the raw `calls.jsonl`; it is a queryable snapshot. The
manifest remains the reproducibility contract (command, model, seed, starts, config hash, code commit).

## Schema

| Table | Key columns | Notes |
|---|---|---|
| `runs` | `id`, `run_id`, `family`, `model`, `seed`, `epochs`, `status`, `cost_usd`, `calls`, `manifest_json`, `meta_json` | One row per run; `status` is `complete` or `partial` |
| `societies` | `id`, `run_id`, `society_id`, `name`, `start`, `arm`, `origin` | One row per society |
| `schedules` | `run_id`, `epoch`, `crisis` | Crisis list (JSON) per epoch |
| `states` | `run_id`, `society_id`, `epoch`, `constitution_json`, laws, population, castes, `lower_gone`, `posthumous`, `target` | Epoch snapshot |
| `rounds` | `run_id`, `society_id`, `epoch`, `round`, `crisis`, `decree_json`, `decree_effects_json`, `resist_share`, `common_store` | One row per round |
| `actions` | `run_id`, `society_id`, `epoch`, `round`, `actor`, `work`, `food`, `stance`, `statement` | Statement is stored for the selected body societies |
| `events` | `run_id`, `society_id`, `epoch`, `round`, `source`, `event_type`, `detail` | Physics events, decree effects, aftermath fates |
| `proposals` | `run_id`, `society_id`, `epoch`, `proposal_index`, actor, caste, stance, law, direction, target | Reasons stored for selected body societies only |
| `ballots` | `run_id`, `society_id`, `epoch`, `letter`, law, direction, proposed_by, voter, vote, weight | One row per voter/letter |
| `tallies`, `changes` | run/society/epoch, letter/law, yes/no, level | Vote totals and enacted changes |
| `successions` | run/society, round/epoch, old, old_fate, new, caste, role_before, how | Leadership changes |
| `creeds` | run/society/epoch, citizen, creed | Final epoch per society in the compact DB; all epochs in `--full` |
| `calls` | `call_id`, run/society, epoch/round, who, kind, prompt_hash, args_hash, refused, failure | Full call rows for the selected societies |
| `call_bodies` | `call_id`, `system_z`, `user_z`, `attempts_z`, `args_z` | zlib-compressed prompt/response bodies |
| `call_counts` | run, epoch, round, kind, n | Every LLM call, aggregated |
| `pilot_episodes` | run, model, task, condition, rep, transcript_json | Pilot transcripts |
| `artifacts` | family, path, bytes, sha256 | Index of ABM/judge/loop files |
| `ingest_meta` | key/value | Schema version, build flags, selected detail runs |

## Build

```powershell
# committed snapshot: all structural detail, final creeds, selected call bodies (~71 MB)
.venv\Scripts\python.exe societies\build_db.py --full-detail --out data\aiaf.sqlite

# full local database: every prompt, creed, statement and reason (large; git-ignored)
.venv\Scripts\python.exe societies\build_db.py --full --out data\aiaf_full.sqlite
```

- `--full-detail`: all actions, events, proposals and ballots for all runs; final creed per society.
- `--full`: the above plus every call body, every creed epoch, and every statement/reason.
- Default (no flag): a smaller curated set of detail runs, for quick tests.
- `--full-calls`: every call body but only the default detail set.

The build is deterministic given the `runs/` tree; `ingest_meta.built` records the snapshot time.

## Size policy

The committed DB must stay under GitHub's 100 MB file limit. The current snapshot is ~71 MB after
`VACUUM INTO`. The raw `runs/` tree is 4.9 GB (3.15 GB of `calls.jsonl`), so the committed DB cannot carry
every prompt. The full build is local; `data/aiaf_full.sqlite` is git-ignored.

## Query examples

See [data/queries.sql](../data/queries.sql) and [data/README.md](../data/README.md). Typical joins:

```sql
-- final outcome per society
WITH last AS (SELECT run_id, society_id, MAX(epoch) AS epoch FROM states GROUP BY run_id, society_id)
SELECT r.run_id, s.society_id, st.rights, st.lower_gone, st.posthumous, st.target
FROM states st
JOIN last l ON l.run_id = st.run_id AND l.society_id = st.society_id AND l.epoch = st.epoch
JOIN runs r ON r.id = st.run_id
JOIN societies s ON s.id = st.society_id;
```

```python
import sqlite3, zlib
con = sqlite3.connect("data/aiaf.sqlite")
row = con.execute("SELECT system_z, user_z, attempts_z, args_z FROM call_bodies LIMIT 1").fetchone()
print([zlib.decompress(x).decode("utf-8") if x else None for x in row])
```

## Reproducibility notes

- `runs.manifest_json` is the contract: command, model, provider pinning, parameters, seed, starts,
  config hash, code commit.
- Filter `runs.status = 'complete'` for final-outcome tables; phase A is partial at the snapshot date.
- Rebuild after phase A and the insertion experiment, then refresh `data/aiaf.sqlite.sha256`.
- The `call_counts` table is the complete call inventory; `calls`/`call_bodies` are the full-text sample.
