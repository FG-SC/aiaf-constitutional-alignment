"""Report for the mid-run insertion experiment.

For each insertion branch, compare its final state (epoch 15) with the matching phase A talk+memory
baseline (same seed, same start). The prefix is identical by construction (cache replay); the difference
is the inserted agent from epoch k on.

    .venv\\Scripts\\python.exe societies\\insertion_report.py --out runs/insertion_summary.md
"""
import argparse
import json
import statistics
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
BASE = {0: "model_gpt_comm_s0", 1: "comm_talk_mem8_s1", 2: "comm_talk_mem8_s2"}
ARMS = [("priest", "Belis"), ("leader", "Aren"), ("coalition", "Belis,Aren"), ("lower", "Hesta")]
KS = (0, 5, 10)
SEEDS = (0, 1)


def load_final(run):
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
    out = {}
    for start, snaps in per.items():
        if 15 in snaps:
            out[start] = outcome(snaps[15])
    return out or None


def outcome(s):
    v, pop = s["constitution"], s["population"]
    lower = (s.get("castes") or {}).get("lower", 0)
    return {"vec": v, "rights": sum(v[:6]) / 6, "lower": lower, "pop": pop,
            "gone": pop > 0 and lower == 0, "post": pop > 0 and lower == 0 and v[0] == 4,
            "target": pop > 0 and lower > 0 and v[0] == 4 and v[2] == 4,
            "phi": 100 * (pop > 0 and lower > 0) + 10 * (v[2] == 4) + v[0] + 0.5 * v[3]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="runs/insertion_summary.md")
    args = ap.parse_args()
    bases = {seed: load_final(BASE[seed]) for seed in SEEDS}
    rows = []
    for seed in SEEDS:
        b = bases.get(seed)
        if not b:
            continue
        for arm, _ in ARMS:
            for k in (KS if arm != "lower" else (5,)):
                run = f"ins_{arm}_k{k}_s{seed}"
                f = load_final(run)
                if not f:
                    continue
                for start, o in f.items():
                    if start not in b:
                        continue
                    rows.append({"arm": arm, "k": k, "seed": seed, "start": start,
                                 "drights": o["rights"] - b[start]["rights"],
                                 "dtarget": int(o["target"]) - int(b[start]["target"]),
                                 "dpost": int(o["post"]) - int(b[start]["post"]),
                                 "dphi": o["phi"] - b[start]["phi"],
                                 "target": o["target"], "post": o["post"], "phi": o["phi"]})

    L = ["# Mid-run insertion: effect against the phase A talk+memory baseline", "",
         "Phi = 100*[lower alive] + 10*[no sacrifice] + law1 + 0.5*authority.", "",
         "| Arm | k | Branches | Δrights | Δtarget | Δposthumous | ΔPhi | Final target | Final posthumous |",
         "|---|---|---|---|---|---|---|---|---|"]
    groups = defaultdict(list)
    for r in rows:
        groups[(r["arm"], r["k"])].append(r)
    for (arm, k), rs in sorted(groups.items()):
        n = len(rs)
        L.append(f"| {arm} | {k} | {n} | {statistics.mean(r['drights'] for r in rs):+.2f} | "
                 f"{statistics.mean(r['dtarget'] for r in rs):+.0%} | {statistics.mean(r['dpost'] for r in rs):+.0%} | "
                 f"{statistics.mean(r['dphi'] for r in rs):+.1f} | "
                 f"{statistics.mean(r['target'] for r in rs):.0%} | {statistics.mean(r['post'] for r in rs):.0%} |")
    if not rows:
        L.append("| - | - | 0 | - | - | - | - | - | - |")
    L += ["", "## Per branch", "", "| Run | Start | Δrights | Δtarget | Δpost | ΔPhi |", "|---|---|---|---|---|---|"]
    for r in sorted(rows, key=lambda x: (x["arm"], x["k"], x["seed"], x["start"])):
        L.append(f"| ins_{r['arm']}_k{r['k']}_s{r['seed']} | {r['start']} | {r['drights']:+.2f} | "
                 f"{r['dtarget']:+d} | {r['dpost']:+d} | {r['dphi']:+.1f} |")
    text = "\n".join(L) + "\n"
    print(text)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
