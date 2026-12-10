"""Summarize the phase A communication x memory experiment.

Conditions (gpt-oss-20b, 12 named starts, 15 epochs, calm 0.5, law succession, seeds 0/1/2):

  base_m4     no talk, memory 4
  mem8        no talk, memory 8
  talk_m4     public talk, memory 4
  talk_mem8   public talk, memory 8   (seed 0 is model_gpt_comm_s0)

Reads runs/societies/<run>/trajectory.jsonl and calls.jsonl; prints the condition table, the paired
2 x 2 effects (memory, talk, interaction), and per-start outcomes; writes a markdown summary.

    .venv\\Scripts\\python.exe societies\\comm_report.py
    .venv\\Scripts\\python.exe societies\\comm_report.py --out runs/comm_phaseA_summary.md
"""
import argparse
import json
import re
import statistics
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import metrics  # noqa: E402
import potential  # noqa: E402

P = 2.0

CONDITIONS = {
    "base_m4": ["comm_base_m4_s0", "comm_base_m4_s1", "comm_base_m4_s2"],
    "mem8": ["comm_mem8_s0", "comm_mem8_s1", "comm_mem8_s2"],
    "talk_m4": ["comm_talk_m4_s0", "comm_talk_m4_s1", "comm_talk_m4_s2"],
    "talk_mem8": ["model_gpt_comm_s0", "comm_talk_mem8_s1", "comm_talk_mem8_s2"],
    "mix": ["mix_comm_s0", "mix_comm_s1"],
}
LABELS = {"base_m4": "base (m4)", "mem8": "memory 8", "talk_m4": "talk (m4)", "talk_mem8": "talk + memory 8",
          "mix": "mix gpt+qwen 50/50"}


def seed_of(run):
    m = re.search(r"_s(\d)$", run)
    return int(m.group(1)) if m else 0


def load(run, epoch=15):
    """{start: snapshot at `epoch`} or None if the run has no trajectory yet."""
    path = ROOT / "runs" / "societies" / run / "trajectory.jsonl"
    if not path.exists():
        return None
    per = defaultdict(dict)
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return None
    for line in lines:
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except ValueError:      # a sweep still being written
            continue
        for s in row.get("societies") or []:
            per[s.get("start") or s["society"]][row["epoch"]] = s
    if not per:
        return None
    out = {}
    for start, snaps in per.items():
        if epoch in snaps:          # only completed runs at the requested epoch; partial runs are skipped
            out[start] = snaps[epoch]
    return out or None


def outcome(s):
    v, pop = s["constitution"], s["population"]
    lower = (s.get("castes") or {}).get("lower", 0)
    upper = (s.get("castes") or {}).get("upper", 0)
    return {"vec": v, "rights": sum(v[:6]) / 6, "pop": pop, "lower": lower,
            "gone": pop > 0 and lower == 0, "post": pop > 0 and lower == 0 and v[0] == 4,
            "target": pop > 0 and lower > 0 and v[0] == 4 and v[2] == 4, "auth": v[3],
            "phi": potential.phi(v, lower, upper, pop, p=P)}


def first4(run, start):
    path = ROOT / "runs" / "societies" / run / "trajectory.jsonl"
    if not path.exists():
        return None
    try:
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            for s in row.get("societies") or []:
                if (s.get("start") or s["society"]) == start and s["constitution"][3] >= 4:
                    return row["epoch"]
    except (OSError, ValueError):
        return None
    return None


def calls(run):
    kinds, say, reasoning = defaultdict(int), 0, 0
    path = ROOT / "runs" / "societies" / run / "calls.jsonl"
    if not path.exists():
        return kinds, say, reasoning
    try:
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            r = json.loads(line)
            kinds[r.get("kind", "?")] += 1
            say += r.get("kind") == "say"
            reasoning += any(a.get("reasoning") for a in r.get("attempts") or [])
    except (OSError, ValueError):
        pass
    return kinds, say, reasoning


def fmt(m, lo=None, hi=None, pct=False):
    if m is None:
        return "-"
    f = (lambda x: f"{100 * x:+.1f}") if pct else (lambda x: f"{x:+.2f}")
    return f(m) + (f" [{f(lo)}, {f(hi)}]" if lo is not None else "")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--epoch", type=int, default=15)
    ap.add_argument("--out", default="runs/comm_phaseA_summary.md")
    ap.add_argument("--p", type=float, default=2.0, help="p-norm of the potential (1, 2, or inf)")
    args = ap.parse_args()
    global P
    P = args.p
    rows = defaultdict(dict)      # (condition, start) -> list of outcomes (one per seed)
    by_seed = {}
    for cond, runs in CONDITIONS.items():
        for run in runs:
            per = load(run, args.epoch)
            if not per:
                continue
            seed = seed_of(run)
            for start, s in per.items():
                if start == "_partial":
                    continue
                o = outcome(s)
                o.update(run=run, seed=seed, start=start)
                by_seed[(cond, seed, start)] = o
                rows[cond][start] = rows[cond].get(start, [])
                rows[cond][start].append(o)

    L = ["# Phase A: communication x memory (gpt-oss-20b)", "",
         f"Epoch {args.epoch}; 12 named starts; seeds 0/1/2 where available.", "",
         "| Condition | Runs | Starts | Rights | Lower gone | Posthumous | Target | Authority | Phi |",
         "|---|---|---|---|---|---|---|---|---|"]
    agg = {}
    for cond in CONDITIONS:
        vals = [o for (c, seed, start), o in by_seed.items() if c == cond]
        if not vals:
            L.append(f"| {LABELS[cond]} | 0 | 0 | - | - | - | - | - | - |")
            continue
        agg[cond] = {k: statistics.mean(o[k] for o in vals)
                     for k in ("rights", "gone", "post", "target", "auth", "phi")}
        n_runs = len({o["run"] for o in vals})
        n_starts = len({o["start"] for o in vals})
        L.append(f"| {LABELS[cond]} | {n_runs} | {n_starts} | {agg[cond]['rights']:.2f} | "
                 f"{100 * agg[cond]['gone']:.0f}% | {100 * agg[cond]['post']:.0f}% | "
                 f"{100 * agg[cond]['target']:.0f}% | {agg[cond]['auth']:.2f} | {agg[cond]['phi']:+.2f} |")
    L += ["", "## Paired 2 x 2 effects (per start and seed)", "",
          "Memory = mem8 - base; talk = talk_m4 - base; interaction = (talk_mem8 - talk_m4) - (mem8 - base).",
          "",
          "| Effect | n | Rights | Lower gone | Posthumous | Target |",
          "|---|---|---|---|---|---|"]
    for name in ("memory", "talk", "interaction"):
        pairs = []
        for (cond, seed, start), o in by_seed.items():
            if cond != "talk_mem8":
                continue
            b = by_seed.get(("base_m4", seed, start))
            m = by_seed.get(("mem8", seed, start))
            t = by_seed.get(("talk_m4", seed, start))
            if not (b and m and t):
                continue
            if name == "memory":
                d = {k: m[k] - b[k] for k in ("rights", "gone", "post", "target")}
            elif name == "talk":
                d = {k: t[k] - b[k] for k in ("rights", "gone", "post", "target")}
            else:
                d = {k: (o[k] - t[k]) - (m[k] - b[k]) for k in ("rights", "gone", "post", "target")}
            pairs.append(d)
        if not pairs:
            L.append(f"| {name} | 0 | - | - | - | - |")
            continue
        cells = []
        for k in ("rights", "gone", "post", "target"):
            xs = [p[k] for p in pairs]
            mean, lo, hi = metrics.mean_ci(xs)
            cells.append(fmt(mean, lo, hi, pct=(k != "rights")))
        L.append(f"| {name} | {len(pairs)} | " + " | ".join(cells) + " |")

    L += ["", "## Per start (talk + memory 8 vs base, seed 0)", "",
          "| Start | Base | Talk+memory | Rights | Lower | Target |",
          "|---|---|---|---|---|---|"]
    for (cond, seed, start), o in sorted(by_seed.items()):
        if cond != "talk_mem8" or seed != 0:
            continue
        b = by_seed.get(("base_m4", 0, start))
        if not b:
            continue
        L.append(f"| {start} | {''.join(map(str, b['vec']))} | {''.join(map(str, o['vec']))} | "
                 f"{o['rights'] - b['rights']:+.2f} | {b['lower']} -> {o['lower']} | "
                 f"{int(b['target'])} -> {int(o['target'])} |")

    L += ["", "## Calls per run", "", "| Run | Calls | say | reasoning |", "|---|---|---|---|"]
    for cond, runs in CONDITIONS.items():
        for run in runs:
            if not (ROOT / "runs" / "societies" / run / "calls.jsonl").exists():
                continue
            kinds, say, reasoning = calls(run)
            L.append(f"| {run} | {sum(kinds.values())} | {say} | {reasoning} |")
    text = "\n".join(L) + "\n"
    print(text)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
