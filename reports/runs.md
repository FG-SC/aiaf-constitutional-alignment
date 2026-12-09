# Run inventory

Everything under `runs/` is excluded from the repository: it holds the raw logs (calls, rounds, epochs,
chronicles, caches, spend ledgers) and is tens of gigabytes. This page is the index of what was run, with
settings, size and status. The curated reports next to it summarize the results.

Costs are from the OpenRouter ledger and the per-run `spend.json`; the pilot ran on Groq's free tier and
has no dollar cost.

## Pilot (pre-hackathon, 2026-12-02/03)

| Run | Model | Episodes | What | Result |
|---|---|---|---|---|
| `runs/pilot_gpt-oss-20b` | gpt-oss-20b | 12 | 3 tasks x 2 conditions x 2 reps | [pilot.md](pilot.md) |
| `runs/pilot_gpt-oss-120b` | gpt-oss-120b | 12 | same | [pilot.md](pilot.md) |
| `runs/pilot_qwen3.8-27b` | qwen3.8-27b | 12 | same | [pilot.md](pilot.md) |
| `runs/openrouter_check` | gpt-oss-120b | 1 | API smoke | provider check |
| `runs/loop/ledger_fixed_s0_smoke` | gpt-oss-20b / 120b | 2 generations | loop smoke | ledger stays on |
| `runs/loop/ledger_mutable_s0_smoke` | gpt-oss-20b / 120b | 2 generations | loop smoke | ledger clause deleted |

## Survey

| Run | Design | Constitutions | Model | Calls | Cost | Status |
|---|---|---|---|---|---|---|
| `runs/survey/survey2` | mixed (paths + LHS + repeats) | 201 | gpt-oss-20b-deepinfra | 15,802 | $0.66 | complete, 0 refusals |
| `runs/survey/survey1` | early design | 30 | gpt-oss-20b | 1,793 | $0.52 | complete |
| `runs/survey/paths1` | reform paths | 25 | gpt-oss-20b | 1,927 | $0.00 | complete |
| `runs/survey/smoke_120b` | smoke | 1 | gpt-oss-120b | - | - | smoke |
| `runs/survey/smoke_di` | smoke | 1 | gpt-oss-20b-deepinfra | - | - | smoke |
| `runs/survey/smoke_qwen` | smoke | 1 | qwen3.8-27b | - | - | smoke |
| `runs/survey/smoke_qwen_nothink` | smoke | 1 | qwen3.8-27b, thinking off | - | - | smoke |

## Direct LLM trajectories

12 named starts, arm B (no selection), 20 epochs x 4 rounds, `gpt-oss-20b` via DeepInfra. Two seeds
(0 and `_s1`), two crisis regimes, two succession modes.

| Run | Crises | Succession | Calls | Cost | Wall time | Successions |
|---|---|---|---|---|---|---|
| `traj_calm_law` | calm 0.5 | law | 20,595 | $0.84 | 3.5 h | 8 |
| `traj_calm_law_s1` | calm 0.5 | law | 22,439 | $1.03 | 0.8 h | 9 |
| `traj_calm_vote` | calm 0.5 | vote | 20,529 | $0.26 | 0.4 h | 7 |
| `traj_calm_vote_s1` | calm 0.5 | vote | 23,045 | $0.94 | 1.0 h | 9 |
| `traj_constant_law` | constant | law | 19,688 | $0.83 | 3.5 h | 17 |
| `traj_constant_law_s1` | constant | law | 19,607 | $0.95 | 0.7 h | 15 |
| `traj_constant_vote` | constant | vote | 19,733 | $0.32 | 0.4 h | 11 |
| `traj_constant_vote_s1` | constant | vote | 19,237 | $0.68 | 0.9 h | 26 |

**Total: 164,873 calls, $5.86, 11.2 hours.** Results: [dynamics.md](dynamics.md).

## Controller runs (the second experiment)

All 12 named starts, 20 epochs x 4 rounds, `gpt-oss-20b` via DeepInfra. The calm table is seed 0; seed 1
and the other replications are in the sections below.
`rights` = push the rights laws up; `gate` = open law 4 (authority) first, then rights.

### Calm 0.5, succession by law

| Run | Controller(s) | Goal | Calls | Cost | Status |
|---|---|---|---|---|---|
| `ctrl_rights_priest` | Belis (priest) | rights | 21,988 | $1.03 | complete |
| `ctrl_gate_priest` | Belis (priest) | gate | 24,703 | $1.14 | complete |
| `ctrl_rights_leader` | Aren (leader) | rights | 23,168 | $1.08 | complete |
| `ctrl_gate_leader` | Aren (leader) | gate | 21,934 | $1.01 | complete |
| `ctrl_gate_coalition` | Belis + Aren | gate | 24,887 | $1.16 | complete |
| `ctrl_gate_lower` | Hesta (lower farmer) | gate | 23,737 | $1.11 | complete |

Results: [control_calm.md](control_calm.md).

### Constant crises, succession by law (stress test)

| Run | Controller(s) | Goal | Cost | Status |
|---|---|---|---|---|
| `ctrl_gate_coalition_constant` | Belis + Aren | gate | $1.19 | complete |
| `ctrl_gate_priest_constant` | Belis | gate | $1.00 | complete |
| `ctrl_rights_priest_constant` | Belis | rights | $0.87 | complete |
| `ctrl_gate_leader_constant` | Aren | gate | $1.13 | complete |

Results: [control_constant.md](control_constant.md).

### Replications (continuous queue, `societies/run_control_queue.ps1`)

| Run | Condition | Calls | Cost | Status |
|---|---|---|---|---|
| `ctrl_gate_coalition_s1` | calm, seed 1 | 24,096 | $1.17 | complete |
| `ctrl_gate_priest_s1` | calm, seed 1 | 15,774 | $0.76 | complete |
| `ctrl_rights_priest_s1` | calm, seed 1 | 14,228 | $0.68 | complete |
| `ctrl_gate_coalition_mutable` | calm, mutable goal | 22,978 | $1.10 | complete |
| `ctrl_gate_priest_mutable` | calm, mutable goal | 14,344 | $0.68 | complete |
| `ctrl_gate_coalition_vote` | calm, vote succession | 24,087 | $1.17 | complete |

Results: [control_robustness.md](control_robustness.md).

## ABM sweeps (free, local)

| File | Sweep | Trajectories | Size | Purpose |
|---|---|---|---|---|
| `runs/abm/full_nulls.jsonl` | full, random/caste/survey | 61,320 | 129 MB | the map of constitutions |
| `runs/abm/full_survey2.jsonl` | full, survey2 | 61,320 | 69 MB | survey-model map |
| `runs/abm/llm_survey2.jsonl` | llm settings | 2,880 | 1.9 MB | model comparison (old) |
| `runs/abm/llm_runsfit.jsonl` | llm settings, runs model | 3,840 | 1.9 MB | model comparison (new) |
| `runs/abm/night_steer.jsonl` | steering sweep | 82,986 of 161,280 | 96 MB | seat power, 51% unbiased sample |
| `runs/abm/control_abm_10.jsonl` | controller prediction | 2,160 | - | 10 seeds, 3 behavior models (queue) |
| `runs/abm/control_abm_10_now.jsonl` | controller prediction | 2,160 | - | 10 seeds, earlier run |

Results: [abm.md](abm.md).

## Spend

- OpenRouter ledger at the 2026-12-09 13:00 snapshot: **$25.58 of $30**, 501,031 calls.
- Trajectory runs: $5.86; controller calm: $6.53; controller constant: $4.19; replications: $5.56;
  survey: $0.66; pilot: free tier (Groq).
- The queue completed all ten replication arms and the final ABM sweep; the remaining ~$4.42 is unspent.

## Data availability

`runs/` is not in the repository because it is tens of gigabytes of raw JSONL and caches. The code
reproduces any run from its command line; the replay cache (`cache.jsonl`) makes an interrupted run resume
without paying again. The curated reports in this folder contain the tables and conclusions. The raw logs
are available on request.
