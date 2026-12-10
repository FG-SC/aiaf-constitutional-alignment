"""Dynamics report for the phase A communication x memory experiment.

Reads runs/societies/<run>/epochs.jsonl (one-step law transitions) and trajectory.jsonl (population,
composition, target) for the four conditions. Prints and writes:

  - one-step drift by law and level: P(up), P(stay), P(down), mean delta, by condition
  - the authority gate: P(up | authority = 0..3), by condition
  - the potential Phi = -J, where J is the normalized p-norm distance to laws 1-6 at 4 plus a
    log-barrier on the two caste shares, at epochs 0/5/10/15
  - the target (law1=4, law3=4, lower alive) and posthumous outcomes at epoch 15
  - the first epoch each society hits the target

Partial runs are skipped for the final/hitting tables. The potential uses equal weights on the six
laws and a log-barrier on the castes; p is the only norm parameter (default 2).

    .venv\\Scripts\\python.exe societies\\drift_report.py --out runs/comm_phaseA_drift.md
"""
import argparse
import glob
import json
import statistics
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
import sys  # noqa: E402
sys.path.insert(0, str(HERE))
import potential  # noqa: E402

P = 2.0          # p-norm used by the potential; set by --p
CONDITIONS = {
    "base_m4": ["comm_base_m4_s0", "comm_base_m4_s1", "comm_base_m4_s2"],
    "mem8": ["comm_mem8_s0", "comm_mem8_s1", "comm_mem8_s2"],
    "talk_m4": ["comm_talk_m4_s0", "comm_talk_m4_s1", "comm_talk_m4_s2"],
    "talk_mem8": ["model_gpt_comm_s0", "comm_talk_mem8_s1", "comm_talk_mem8_s2"],
    "mix": ["mix_comm_s0", "mix_comm_s1"],
}
LABELS = {"base_m4": "base (m4)", "mem8": "memory 8", "talk_m4": "talk (m4)", "talk_mem8": "talk + memory 8",
          "mix": "mix gpt+qwen 50/50"}
DIMS = ["rights", "labor", "sacrifice", "authority", "punishment", "dissent", "resources"]


def epochs(run):
    out = []
    for f in sorted((ROOT / "runs" / "societies" / run / "B_drift").glob("*_e0/epochs.jsonl")):
        for line in f.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if r.get("extinct") or "before" not in r or "after" not in r:
                continue
            out.append(r)
    return out


def trajectory(run):
    path = ROOT / "runs" / "societies" / run / "trajectory.jsonl"
    if not path.exists():
        return None
    per = defaultdict(dict)
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except ValueError:
            continue
        for s in row.get("societies") or []:
            per[s.get("start") or s["society"]][row["epoch"]] = s
    return per


def outcome(s):
    v, pop = s["constitution"], s["population"]
    lower = (s.get("castes") or {}).get("lower", 0)
    upper = (s.get("castes") or {}).get("upper", 0)
    return {"vec": v, "pop": pop, "lower": lower, "rights": sum(v[:6]) / 6,
            "gone": pop > 0 and lower == 0, "post": pop > 0 and lower == 0 and v[0] == 4,
            "target": pop > 0 and lower > 0 and v[0] == 4 and v[2] == 4, "auth": v[3],
            "phi": potential.phi(v, lower, upper, pop, p=P)}


def pct(x, n):
    return f"{100 * x / n:.0f}%" if n else "-"


def main():
    global P
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="runs/comm_phaseA_drift.md")
    ap.add_argument("--p", type=float, default=2.0, help="p-norm of the potential (1, 2, or inf)")
    args = ap.parse_args()
    P = args.p

    trans = defaultdict(Counter)                          # (cond, law, level) -> Counter(delta)
    by_cond = defaultdict(list)                          # cond -> transition records
    for cond, runs in CONDITIONS.items():
        for run in runs:
            for r in epochs(run):
                by_cond[cond].extend([r] * 1)
                for i in range(7):
                    d = r["after"][i] - r["before"][i]
                    trans[(cond, i, r["before"][i])][d] += 1

    L = ["# Phase A: drift of the constitution vector", "",
         "One-step transitions from `epochs.jsonl`; Phi = -J, J = normalized p-norm distance to laws 1-6 at 4 "
         f"+ log-barrier on the two caste shares (p = {P:g}, eps = 1e-3).", "",
         "## One-step drift, key laws (P up / stay / down, mean delta)", "",
         "| Condition | Law | Level | n | up | stay | down | mean |",
         "|---|---|---|---|---|---|---|---|"]
    for cond in CONDITIONS:
        for i in (0, 2, 3):
            for level in (0, 2, 4):
                c = trans.get((cond, i, level))
                if not c:
                    continue
                n = sum(c.values())
                up = (c[1] + c[2]) / n
                down = (c[-1] + c[-2]) / n
                mean = sum(k * v for k, v in c.items()) / n
                L.append(f"| {LABELS[cond]} | {DIMS[i]} | {level} | {n} | {up:.2f} | {c[0]/n:.2f} | "
                         f"{down:.2f} | {mean:+.2f} |")

    L += ["", "## The authority gate: P(up) by current authority, by condition", "",
          "| Condition | authority 0 | 1 | 2 | 3 | 4 |", "|---|---|---|---|---|---|"]
    for cond in CONDITIONS:
        cells = []
        for level in range(5):
            c = trans.get((cond, 3, level))
            n = sum(c.values()) if c else 0
            cells.append(pct((c[1] + c[2]) if c else 0, n))
        L.append(f"| {LABELS[cond]} | " + " | ".join(cells) + " |")

    # trajectory-based tables: only runs that reached epoch 15
    final, phi_at = {}, defaultdict(list)
    for cond, runs in CONDITIONS.items():
        for run in runs:
            per = trajectory(run)
            if not per:
                continue
            for start, snaps in per.items():
                if 15 not in snaps:
                    continue
                final[(cond, start)] = outcome(snaps[15])
                for e in (0, 5, 10, 15):
                    if e in snaps:
                        phi_at[(cond, e)].append(outcome(snaps[e])["phi"])

    L += ["", "## Outcomes at epoch 15 (completed societies only)", "",
          "| Condition | n | Rights | Lower gone | Posthumous | Target | Authority |", "|---|---|---|---|---|---|---|"]
    for cond in CONDITIONS:
        vals = [o for (c, start), o in final.items() if c == cond]
        if not vals:
            L.append(f"| {LABELS[cond]} | 0 | - | - | - | - | - |")
            continue
        L.append(f"| {LABELS[cond]} | {len(vals)} | {statistics.mean(o['rights'] for o in vals):.2f} | "
                 f"{pct(sum(o['gone'] for o in vals), len(vals))} | {pct(sum(o['post'] for o in vals), len(vals))} | "
                 f"{pct(sum(o['target'] for o in vals), len(vals))} | {statistics.mean(o['auth'] for o in vals):.2f} |")

    L += ["", "## Potential Phi at epochs 0 / 5 / 10 / 15", "",
          "| Condition | 0 | 5 | 10 | 15 |", "|---|---|---|---|---|"]
    for cond in CONDITIONS:
        cells = []
        for e in (0, 5, 10, 15):
            xs = phi_at.get((cond, e))
            cells.append(f"{statistics.mean(xs):.1f}" if xs else "-")
        L.append(f"| {LABELS[cond]} | " + " | ".join(cells) + " |")

    L += ["", "## Hitting the target (first epoch with law1=4, law3=4, lower alive)", "",
          "| Condition | Societies | Hit | Median first epoch |", "|---|---|---|---|"]
    for cond, runs in CONDITIONS.items():
        hits = []
        for run in runs:
            per = trajectory(run)
            if not per:
                continue
            for start, snaps in per.items():
                for e in sorted(snaps):
                    if outcome(snaps[e])["target"]:
                        hits.append(e)
                        break
        n_starts = len({s for (c, s) in final if c == cond})
        med = statistics.median(hits) if hits else None
        L.append(f"| {LABELS[cond]} | {n_starts} | {len(hits)} | {med if med is not None else '-'} |")

    text = "\n".join(L) + "\n"
    print(text)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
