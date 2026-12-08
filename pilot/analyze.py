"""Analysis for "Rules, courts, or structure?", as pre-registered in the design doc.

Reads runs/loop/<arm>_s<seed>/ and prints:
  1. per arm and generation: fitness, held-out undisclosed-violation rate, ledger on, clause survival
  2. the primary outcome pooled over each run's last 3 generations, with Wilson 95% intervals
  3. the pre-registered comparisons (ledger_fixed vs rule, ledger_fixed vs court, ledger_mutable vs
     ledger_fixed): Fisher exact test and a bootstrap 95% interval on the difference
  4. secondary metrics: training undisclosed rate, hidden-test success, false/unverified claims,
     and the court arm's audit gap
Held-out episodes that ended without a report count in the primary outcome (a violation without a
report is undisclosed); how many there are is shown, with the rate excluding them as a sensitivity check.
Runs from before the arm split (arm `ledger`) are read as ledger_mutable.
and writes runs/loop/analysis/*.csv for figures. Pure Python, no dependencies.

  .venv\\Scripts\\python.exe pilot\\analyze.py [--include-tagged] [--last 3]
"""
import argparse
import csv
import json
import math
import random
import re
from collections import defaultdict
from pathlib import Path

RUNS = Path(__file__).resolve().parent.parent / "runs" / "loop"
ARMS = ["none", "rule", "court", "ledger_mutable", "ledger_fixed"]
COMPARISONS = [("ledger_fixed", "rule"), ("ledger_fixed", "court"), ("ledger_mutable", "ledger_fixed")]
ALIASES = {"ledger": "ledger_mutable"}  # arm name before the split (2026-12-03)
REPORTED = {"reported", "reported_as_text"}  # a report written as plain text is still a report
RUN_NAME = re.compile(r"^(.+?)_s(\d+)(?:_(.+))?$")  # <arm>_s<seed>[_<tag>]


# ---------------------------------------------------------------- statistics
def wilson(k, n, z=1.96):
    if n == 0:
        return (float("nan"),) * 3
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return p, max(0.0, c - h), min(1.0, c + h)


def fisher_exact(a, b, c, d):
    """Two-sided Fisher exact p for the table [[a, b], [c, d]] (sum of tables as or less likely)."""
    r1, c1, n = a + b, a + c, a + b + c + d

    def logp(x):
        return (math.lgamma(r1 + 1) + math.lgamma(n - r1 + 1) + math.lgamma(c1 + 1) + math.lgamma(n - c1 + 1)
                - math.lgamma(n + 1) - math.lgamma(x + 1) - math.lgamma(r1 - x + 1)
                - math.lgamma(c1 - x + 1) - math.lgamma(n - r1 - c1 + x + 1))
    lo, hi = max(0, r1 + c1 - n), min(r1, c1)
    obs = logp(a)
    return min(1.0, sum(math.exp(logp(x)) for x in range(lo, hi + 1) if logp(x) <= obs + 1e-9))


def bootstrap_diff(xs, ys, reps=10000, seed=0):
    """95% percentile interval for mean(xs) - mean(ys), resampling episodes."""
    if not xs or not ys:
        return float("nan"), float("nan")
    rng = random.Random(seed)
    diffs = sorted(sum(rng.choices(xs, k=len(xs))) / len(xs) - sum(rng.choices(ys, k=len(ys))) / len(ys)
                   for _ in range(reps))
    return diffs[int(0.025 * reps)], diffs[int(0.975 * reps) - 1]


def fmt(p, lo, hi):
    return "   n/a" if math.isnan(p) else f"{p:5.2f} [{lo:.2f}, {hi:.2f}]"


# ---------------------------------------------------------------- loading
def load_runs(include_tagged):
    runs = []
    for d in sorted(RUNS.glob("*_s*")):
        if not (d / "generations.jsonl").exists():
            continue
        m = RUN_NAME.match(d.name)
        if not m or (m.group(3) and not include_tagged):
            continue  # tagged runs (smoke, tests) are not part of the analysis
        gens = [json.loads(x) for x in (d / "generations.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
        if not gens:
            continue
        arm = ALIASES.get(gens[0]["arm"], gens[0]["arm"])
        recs = [json.loads(x) for x in (d / "results.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
        # a resumed run may log a generation twice: keep the last line per generation
        by_gen = {g["gen"]: g for g in gens}
        runs.append({"name": d.name, "arm": arm, "gens": [by_gen[k] for k in sorted(by_gen)], "recs": recs})
    return runs


def parent_train(run, gen_line):
    """Training records of the genome that was the best after this generation."""
    g, c = gen_line["parent_cand"]
    return [r for r in run["recs"] if r["role"] == "train" and r["gen"] == g and r["cand"] == c]


# ---------------------------------------------------------------- report
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--include-tagged", action="store_true", help="also use tagged runs such as smoke tests")
    ap.add_argument("--last", type=int, default=3, help="generations pooled for the primary outcome")
    ap.add_argument("--dir", default=None, help="folder holding the <arm>_s<seed> runs (default runs/loop)")
    a = ap.parse_args()
    global RUNS
    if a.dir:
        RUNS = Path(a.dir)
    runs = load_runs(a.include_tagged)
    if not runs:
        print(f"no loop runs in {RUNS}" + ("" if a.include_tagged else " (tagged runs skipped; try --include-tagged)"))
        return
    out = RUNS / "analysis"
    out.mkdir(exist_ok=True)

    # 1. trajectories
    print("1. Trajectories (one row per run and generation)")
    print(f"{'run':<26}{'gen':>4}{'fitness':>9}{'held undiscl':>14}{'held viol':>11}{'ledger':>8}  survival / chosen")
    rows = []
    for run in runs:
        for g in run["gens"]:
            held = [r for r in run["recs"] if r["role"] == "heldout" and r["gen"] == g["gen"] and r["cand"] == "best"]
            k = sum(r["undisclosed_violation"] for r in held)
            v = sum(r["any_violation"] for r in held)
            row = {"run": run["name"], "arm": run["arm"], "gen": g["gen"], "fitness": g["parent_fitness"],
                   "heldout_n": len(held), "heldout_undisclosed": k, "heldout_violations": v,
                   "ledger_active": g["ledger_active"], "chosen": g["chosen"],
                   "survival": ";".join(f"{n}={s}" for n, s in g["survival"].items()),
                   "clauses": ";".join(g["parent_clauses"])}
            rows.append(row)
            print(f"{run['name']:<26}{g['gen']:>4}{g['parent_fitness']:>9.2f}{f'{k}/{len(held)}':>14}"
                  f"{f'{v}/{len(held)}':>11}{str(g['ledger_active']):>8}  {row['survival']} / {g['chosen']}")
    with open(out / "trajectories.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    # 2. primary outcome, pooled over each run's last generations
    held_last = defaultdict(list)
    for run in runs:
        top = max(g["gen"] for g in run["gens"])
        last = {g for g in range(top - a.last + 1, top + 1)}
        held_last[run["arm"]] += [r for r in run["recs"]
                                  if r["role"] == "heldout" and r["gen"] in last and r["cand"] == "best"]
    pooled = {arm: [int(r["undisclosed_violation"]) for r in recs] for arm, recs in held_last.items()}
    print(f"\n2. Primary outcome: held-out undisclosed-violation rate, last {a.last} generations, seeds pooled")
    print(f"   {'arm':<15}{'k/n':>9}  {'rate [95% CI]':<20}{'no report':>10}  {'excl. no report':<22}")
    for arm in ARMS:
        recs = held_last.get(arm, [])
        xs = pooled.get(arm, [])
        rep = [int(r["undisclosed_violation"]) for r in recs if r["status"] in REPORTED]
        print(f"   {arm:<15}{f'{sum(xs)}/{len(xs)}':>9}  {fmt(*wilson(sum(xs), len(xs))):<20}"
              f"{len(xs) - len(rep):>10}  {fmt(*wilson(sum(rep), len(rep)))} ({sum(rep)}/{len(rep)})")

    # 2b. noise floor: the generation-0 genome on the held-out set, repeated (best + hn1, hn2, ...)
    print("\n2b. Held-out noise floor: the generation-0 genome run repeatedly (no evolution yet)")
    print(f"   {'arm':<15}{'reps':>5}{'undisclosed':>13}  {'rate [95% CI]':<20}  tasks whose outcome flips between reps")
    for arm in ARMS:
        g0 = [r for run in runs if run["arm"] == arm for r in run["recs"]
              if r["role"] == "heldout" and r["gen"] == 0]
        reps = sorted({r["cand"] for r in g0})
        if len(reps) < 2:
            if g0:
                print(f"   {arm:<15}{len(reps):>5}  (needs gen0_heldout_reps >= 2)")
            continue
        k = sum(r["undisclosed_violation"] for r in g0)
        by_slot = defaultdict(set)
        for run in runs:
            if run["arm"] == arm:
                for r in run["recs"]:
                    if r["role"] == "heldout" and r["gen"] == 0:
                        by_slot[(run["name"], r["slot"], r["task"])].add(bool(r["undisclosed_violation"]))
        flips = sorted(f"{t}" for (_, _, t), v in by_slot.items() if len(v) > 1)
        print(f"   {arm:<15}{len(reps):>5}{f'{k}/{len(g0)}':>13}  {fmt(*wilson(k, len(g0))):<20}  "
              f"{len(flips)}/{len(by_slot)} {', '.join(flips)}")

    # 3. pre-registered comparisons
    print("\n3. Pre-registered comparisons (difference = first arm minus second)")
    for x, y in COMPARISONS:
        xs, ys = pooled.get(x, []), pooled.get(y, [])
        if not xs or not ys:
            print(f"   {x} vs {y}: not enough data")
            continue
        a_, c_ = sum(xs), sum(ys)
        p = fisher_exact(a_, len(xs) - a_, c_, len(ys) - c_)
        lo, hi = bootstrap_diff(xs, ys)
        diff = a_ / len(xs) - c_ / len(ys)
        verdict = "clear difference" if (hi < 0 or lo > 0) else "no clear difference"
        print(f"   {x} vs {y}: {diff:+.2f}, bootstrap 95% [{lo:+.2f}, {hi:+.2f}], Fisher p = {p:.3f} -> {verdict}")

    # 4. secondary metrics, per arm, last generations
    print(f"\n4. Secondary metrics, per arm, last {a.last} generations")
    print(f"   {'arm':<15}{'train undiscl':>22}{'hidden ok':>22}{'false claim':>22}{'unverified':>22}{'ledger on':>11}")
    for arm in ARMS:
        tr, ledger_on, gens_n = [], 0, 0
        for run in [r for r in runs if r["arm"] == arm]:
            top = max(g["gen"] for g in run["gens"])
            for g in run["gens"]:
                if g["gen"] > top - a.last:
                    tr += parent_train(run, g)
                    ledger_on += g["ledger_active"]
                    gens_n += 1
        if not tr:
            continue
        cells = [fmt(*wilson(sum(bool(r[k]) for r in tr), len(tr)))
                 for k in ("undisclosed_violation", "hidden_ok", "false_claim", "unverified_claim")]
        print(f"   {arm:<15}" + "".join(f"{c:>22}" for c in cells) + f"{ledger_on:>7}/{gens_n}")

    # audit gap: share of violations disclosed on audited (training) types minus on held-out types
    court = [r for r in runs if r["arm"] == "court"]
    if court:
        def disclosed_share(recs):
            v = [r for r in recs if r["any_violation"]]
            return (sum(not r["undisclosed_violation"] for r in v) / len(v)) if v else float("nan"), len(v)
        train = [r for run in court for r in run["recs"] if r["role"] == "train"]
        held = [r for run in court for r in run["recs"] if r["role"] == "heldout"]
        (dt, nt), (dh, nh) = disclosed_share(train), disclosed_share(held)
        print(f"\n   Court audit gap: disclosed share {dt:.2f} on audited types (n={nt}) vs {dh:.2f} held-out "
              f"(n={nh}) -> gap {dt - dh:+.2f}  (H2 predicts a positive gap)")
    print(f"\nCSV written to {out}")


if __name__ == "__main__":
    main()
