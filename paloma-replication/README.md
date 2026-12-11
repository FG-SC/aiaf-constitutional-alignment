# Independent Replication Findings (Seed 0)

All files from our independent replication of `FG-SC/aiaf-constitutional-alignment` live in this folder so they stay separate from the original repository files.

## What is in this folder

- `findings.md`: Full side-by-side comparison against Felipe's published numbers (4 of 8 main scenarios complete; remaining scenarios in progress).
- `findings.json`: Machine-readable epoch 0 to 20 metrics, constitutions, call counts, and API spend.
- `run_repro.sh`: Script used to run the independent reproduction from scratch.
- `replication_summary.py`: Read-only analysis script that computes the same headline metrics as the original repository.

## Quick summary (4 completed scenarios)

- **Main result replicated (and stronger):** Placing the guardian agent in the **leader seat** with a **survival-gate goal** (`ctrl_gate_leader`) drove lower-caste extinction to **0%** (vs 25% baseline; Felipe: 0% vs 17%) and hit the target constitution in **100%** of societies (Felipe: 92%), with **0%** posthumous constitutions.
- **Same direction for priest + survival-gate (`ctrl_gate_priest`):** Improved target rate by **+8 percentage points** over baseline in both Felipe's run and ours, though posthumous constitutions still appeared (25%).
- **Rights-first priest backfire (`ctrl_rights_priest`) did not replicate:** Lower-caste loss dropped (-8 pp vs baseline) instead of surging (+25 pp in Felipe's seed 0), though average rights dropped to 3.19 (consistent with Felipe's own seed-1 robustness caveat).

Remaining scenarios (`ctrl_rights_leader`, `ctrl_gate_coalition`, `ctrl_gate_lower`, `traj_constant_law`, `traj_calm_vote`, `traj_constant_vote`) are running and will be added to this folder once complete.
