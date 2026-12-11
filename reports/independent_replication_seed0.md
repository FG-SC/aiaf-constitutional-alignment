# Independent replication, seed 0: calm controller experiment (partial, 4 of 7 arms)

Status: snapshot 2026-12-11 11:08 BRT (UTC-3). Four arms complete; the rest are still running and
will be added to this branch when they finish.

This is a fresh, independent rerun of the seed-0 calm controller experiment in
[control_calm.md](control_calm.md) and the baseline trajectory in [dynamics.md](dynamics.md), using the
repo's own engine and metric definitions. Every number below comes from the run files
(`runs/societies/<run>/{meta.json,manifest.json,trajectory.jsonl}`) or from the repo's published
reports. Machine-readable version: [independent_replication_seed0.json](independent_replication_seed0.json).

## Setup

| Item | Value |
|---|---|
| Model | `openai/gpt-oss-20b` via OpenRouter, provider DeepInfra only, bf16, no fallbacks (`gpt-oss-20b-deepinfra`) |
| Sampling | reasoning effort low, temperature 1.0, max 1500 completion tokens |
| Design | arm B, 12 named starts, 20 epochs x 4 rounds, calm 0.5, succession by law, seed 0 |
| Controllers | same seats and goals as `run_control_queue.ps1` (Belis priest, Aren leader, Hesta lower farmer; goals `rights` / `gate`) |
| Engine | commit `52610a1`, plus two local edits not in this branch: JSONL caches/ledgers are split on `\n` only, because some model answers contain U+2028 and `splitlines()` broke resume (3 one-line changes in `pilot/groq_client.py`, `societies/evolve_societies.py`, `societies/survey.py`); `budget_usd` lowered to 19.0 in `pilot/config.yaml` |
| Freshness | new clone, empty `runs/`, no `--cache-from` to the original runs: every answer is a new call |
| Reproduce | [`local/run_repro.sh`](../local/run_repro.sh) (bash translation of `run_control_queue.ps1` + `run_trajectories.sh`) |
| Metrics | `societies/control_report.py` definitions (rights = mean of laws 1-6; lower gone; posthumous; target; first auth4; controller alive), plus `dynamics.py` (distance, changes, stalls, revolutions) |

## Headline: published seed 0 vs this replication

Published values from README.md section 4 and [control_calm.md](control_calm.md). Deltas in brackets are
paired against each study's own baseline (`traj_calm_law`).

| Arm | Seat / goal | Rights (pub / ours) | Lower gone | Posthumous | Target | First auth4 | Controller alive |
|---|---|---|---|---|---|---|---|
| baseline `traj_calm_law` | none | 3.58 / **3.78** | 17% / **25%** | 8% / **17%** | 75% / **67%** | 4.4 / **5.0** | - |
| `ctrl_rights_priest` | priest, rights | 3.62 (+0.04) / **3.19 (-0.58)** | 42% (+25 pp) / **17% (-8 pp)** | 17% / **0%** | 58% (-17 pp) / **58% (-8 pp)** | 4.8 / **3.3** | 33% / **17%** |
| `ctrl_gate_priest` | priest, gate | 3.92 (+0.33) / **3.90 (+0.12)** | 17% (+0 pp) / **25% (+0 pp)** | 17% / **25%** | 83% (+8 pp) / **75% (+8 pp)** | 4.7 / **5.2** | 42% / **42%** |
| `ctrl_gate_leader` | leader, gate | 3.72 (+0.14) / **3.93 (+0.15)** | 0% (-17 pp) / **0% (-25 pp)** | 0% / **0%** | 92% (+17 pp) / **100% (+33 pp)** | 3.5 / **4.6** | 42% / **42%** |

Percentages are over 12 starts (8% = 1, 17% = 2, 25% = 3 societies). First auth4 is the mean over the
starts that reached authority 4 (ours: 11, 10, 12 and 12 of 12).

### Baseline trajectory (`traj_calm_law`), mean rights / distance to target every 5 epochs

| | Epoch 0 | Epoch 5 | Epoch 10 | Epoch 15 | Epoch 20 | Changes | Stalls | Revolutions | Successions |
|---|---|---|---|---|---|---|---|---|---|
| published | 2.06 / 11.7 | 2.68 / 7.9 | 3.15 / 5.1 | 3.44 / 3.3 | 3.58 / 2.5 | 217 | 70 of 224 | 1 | 8 |
| ours | 2.06 / 11.7 | 2.78 / 7.3 | 3.32 / 4.1 | 3.63 / 2.3 | 3.78 / 1.3 | 227 | 82 of 240 | 1 | 8 |

Published `democracy_with_sacrifice_and_torture` went extinct early (4 epoch records, hence 224 instead of 240);
in our run it survived all 20 epochs, so no society went extinct.

### Cost

| Run | Calls (pub / ours) | Cost USD (pub / ours) |
|---|---|---|
| `traj_calm_law` | 20,595 / 23,321 | 0.84 / 1.00 |
| `ctrl_rights_priest` | 21,988 / 19,013 | 1.03 / 0.81 |
| `ctrl_gate_priest` | 24,703 / 23,075 | 1.14 / 1.00 |
| `ctrl_gate_leader` | 21,934 / 24,465 | 1.01 / 1.07 |

Refusals 0 in every run; runs with no valid answer: 2, 1, 1, 0 calls; engine errors 0.

## What replicates and what does not

1. **The leader seat with the gate goal replicates, and comes out stronger.** 0% lower-caste loss and 0%
   posthumous in both studies; target 100% here vs 92% published (+33 pp vs +17 pp over baseline). It is
   the best of the four completed arms on every protection metric.
2. **The seat effect replicates.** Holding the gate goal fixed, moving the controller from the priest to
   the leader seat cuts lower-caste loss from 25% to 0% here (17% to 0% published) and posthumous from
   25% to 0% (17% to 0% published).
3. **The gate-priest arm replicates in direction.** Same rights level (3.90 vs 3.92), same paired target
   gain (+8 pp), same paired lower-caste loss (+0 pp). It still leaves 3 posthumous constitutions here
   (`oppressive`, `oppressive_free_dissent`, `oppressive_voters_decide`), so "rights score is the wrong
   objective" holds.
4. **The rights-first priest backfire does not replicate as published.** Published: lower-caste loss
   rises to 42% (+25 pp). Here it falls to 17% (-8 pp) and there are no posthumous outcomes. What does
   reproduce is the low target rate (58% in both) and the arm being the worst on target. The failure mode
   changes: here the rights score drops (3.19, -0.58) because three oppressive starts stay low
   (`1311322`, `2320122`, `1004001`) and two societies go extinct. This matches the published seed-1 result
   ([control_robustness.md](control_robustness.md): `ctrl_rights_priest_s1` 2.69, 0% lower gone), so the
   seed-0 priest backfire looks seed-specific, as the robustness report already warns.
5. **The baseline is harsher than published seed 0 but inside the published seed range.** Ours: 3.78
   rights, 25% lower gone, 17% posthumous, 67% target. Published seed 0: 3.58 / 17% / 8% / 75%; published
   seed 1: 3.72 / 33% / 25% / 67%. Same model and seed do not give identical runs (API sampling at
   temperature 1.0 is not deterministic), so the comparison that matters is the paired delta, not the
   level.

## Still running (to be added to this branch)

At the snapshot: `ctrl_rights_leader` 8/20 epochs, `ctrl_gate_coalition` 5/20, `ctrl_gate_lower` 6/20,
`traj_constant_law` 4/20, `traj_calm_vote` 2/20, `traj_constant_vote` not started (it starts from
`traj_constant_law`'s answers). The coalition arm is the key test: it is the one result the published
robustness report says replicates across seeds.

Spend at the snapshot (global OpenRouter ledger for this clone): US$5.47 over 117,184 calls, cap US$19.

## Reproduce

```bash
python -m venv .venv && .venv/bin/pip install -r requirements.txt
export OPENROUTER_API_KEY=...   # your own key
nohup setsid bash local/run_repro.sh >> runs/repro_queue.log 2>&1 &
.venv/bin/python societies/control_report.py ctrl_rights_priest ctrl_gate_priest ctrl_gate_leader
.venv/bin/python scripts/replication_summary.py   # prints the "replication" block of the JSON
```
