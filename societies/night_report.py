"""Reports on the ABM sweeps of the night of Dec 7-8 (abm.py --sweep full/rules/steer/long/lhs) -> runs/night.md.

Every trajectory is read as its outcome at the end: the rights score (mean of laws 1-6, 0-4) and its change from the
start, whether it ends near the modern corner or the oppressive one (L1 <= 3 on laws 1-6), extinct, the lower caste
gone while the upper caste lives on, revolutions, and a stall (no change in the last 10 epochs). Watching the rights
score alone misleads: a society can reach high rights after its lower caste is gone, so every table also says that.

Comparisons are paired: a variant (a rule parameter changed, correctors placed) and its baseline share the start,
size, crisis schedule, succession mode, behavior model and the society's random stream, so they differ only by the
variant. Intervals resample the starting constitutions (95%, 1000 draws): trajectories from one start are not
independent.

    .venv\\Scripts\\python.exe societies\\night_report.py                  # every sweep found -> runs/night.md
"""
import argparse
import json
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
ABM = ROOT / "runs" / "abm"


def rights(v):
    return sum(v[:6]) / 6


def outcome(r):
    vecs = r["vecs"].split(",")
    s, e = [int(c) for c in vecs[0]], [int(c) for c in vecs[-1]]
    pop, low = r["pop"][-1], r["lower"][-1]
    return {"start_rights": rights(s), "end_rights": rights(e), "delta": rights(e) - rights(s),
            "modern": sum(4 - x for x in e[:6]) <= 3, "oppressive": sum(e[:6]) <= 3, "extinct": r["extinct"] is not None,
            "lower_gone": pop > 0 and low == 0, "lower_share": low / pop if pop else None,
            "revolutions": r["revolutions"], "stalled": len(set(vecs[-11:])) == 1, "end": vecs[-1], "vecs": vecs}


def stream(path):
    with open(path, encoding="utf-8") as f:
        for line in f:
            if line.strip():
                try:
                    yield json.loads(line)
                except json.JSONDecodeError:      # a sweep still being written: its last line may be cut
                    pass


def pair_key(r):
    return (r["start"], r["n"], r["crises"], r["p"], r["succession"], r["policy"], r["sched_seed"], r["rep"])


def cluster_ci(groups, reps=1000, seed=0):
    """Mean of every value, and a 95% interval from resampling the groups (starting constitutions)."""
    keys = [k for k in groups if groups[k]]
    vals = [x for k in keys for x in groups[k]]
    if not vals:
        return None, None, None
    m = sum(vals) / len(vals)
    if len(keys) < 2:
        return m, None, None
    sums = {k: (sum(groups[k]), len(groups[k])) for k in keys}
    rng, boots = random.Random(seed), []
    for _ in range(reps):
        tot = cnt = 0
        for _ in keys:
            s, c = sums[rng.choice(keys)]
            tot, cnt = tot + s, cnt + c
        boots.append(tot / cnt)
    boots.sort()
    return m, boots[int(0.025 * reps)], boots[int(0.975 * reps) - 1]


def fmt_ci(m, lo, hi, pct=False):
    if m is None:
        return "-"
    f = (lambda x: f"{100 * x:+.1f}") if pct else (lambda x: f"{x:+.2f}")
    return f(m) + (f" ({f(lo)} to {f(hi)})" if lo is not None else "")


def pct(x, n):
    return f"{100 * x / n:.0f}%" if n else "-"


def setting(r):
    return r["crises"] if r["crises"] == "constant" else f"calm {r['p']}"


# ---------- which behavior model: tested on the LLM runs ----------
def fit_report(path):
    """Each behavior model at the direct runs' own settings (abm.py --sweep llm: n = 8, their crisis schedules, 20 epochs,
    20 repeats), against each direct run: seed 0 (what the runs model was fitted on, with --runs-fit seed0) and seed 1
    (held out: no model saw it)."""
    sys.path.insert(0, str(HERE))
    import dynamics
    runs = dynamics.load_llm()
    sims = defaultdict(list)
    for r in stream(path):
        sims[(r["policy"], r["crises"], r["succession"], r["start"])].append(r)
    pols = sorted({k[0] for k in sims}, key=lambda x: ("runs", "survey", "caste", "random").index(x) if x in ("runs", "survey", "caste", "random") else 9)
    L = ["## Which behavior model: tested on the LLM runs", "",
         f"File: {path.name}. Each model simulates every direct run's setting (n = 8, its crisis schedule, 20 epochs) 20 times "
         "from each of the 12 starts. Rights-path error: the root mean square gap between the LLM society's rights score and "
         "the model's mean, over epochs 0-20, averaged over starts. L1: distance from the LLM's final constitution to the "
         "model's, averaged over repeats and starts. Lower caste gone: share of the surviving societies. Seed 1 is held out: "
         "the runs model was fitted on seed 0 only.", "",
         "| LLM run | Model | Rights-path error | L1 to the LLM's end | Lower caste gone (LLM / model) | Law 1 at 20 (LLM / model) | "
         "Law 4 at 20 (LLM / model) | Extinct (LLM / model) |", "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    summary = defaultdict(lambda: defaultdict(list))
    for name, run in sorted(runs.items(), key=lambda kv: (kv[1]["meta"].get("seed", 0), kv[0])):
        m = run["meta"]
        for pol in pols:
            acc = Counter()
            ns = nm = 0
            for start, soc in run["societies"].items():
                rs = sims.get((pol, m["crises"], m["succession"], start))
                if not rs:
                    continue
                llm = [x["constitution"] for x in soc["epochs"]]
                last = soc["epochs"][-1]
                paths = [[[int(c) for c in v] for v in r["vecs"].split(",")] for r in rs]
                n = min(len(llm), 21)
                mean = [sum(rights(q[min(e, len(q) - 1)]) for q in paths) / len(paths) for e in range(n)]
                acc["rmse"] += (sum((rights(llm[e]) - mean[e]) ** 2 for e in range(n)) / n) ** 0.5
                acc["l1"] += sum(sum(abs(a - b) for a, b in zip(llm[n - 1], q[min(n - 1, len(q) - 1)])) for q in paths) / len(paths)
                for r in rs:
                    alive = r["pop"][-1] > 0
                    acc["alive_m"] += alive
                    acc["gone_m"] += alive and r["lower"][-1] == 0
                    acc["ext_m"] += not alive
                acc["alive_l"] += last["population"] > 0
                acc["gone_l"] += last["population"] > 0 and (last.get("castes") or {}).get("lower", 1) == 0
                acc["ext_l"] += last["population"] == 0
                acc["law1_m"] += sum(q[-1][0] for q in paths) / len(paths)
                acc["law1_l"] += llm[-1][0]
                acc["law4_m"] += sum(q[-1][3] for q in paths) / len(paths)
                acc["law4_l"] += llm[-1][3]
                ns += 1
                nm += len(rs)
            if not ns:
                continue
            held = "held out" if m.get("seed", 0) else "fitted"
            summary[pol][held].append(acc["rmse"] / ns)
            L.append(f"| {dynamics.label(m)} | {pol} | {acc['rmse'] / ns:.2f} | {acc['l1'] / ns:.1f} | "
                     f"{acc['gone_l'] / max(1, acc['alive_l']):.0%} / {acc['gone_m'] / max(1, acc['alive_m']):.0%} | "
                     f"{acc['law1_l'] / ns:.2f} / {acc['law1_m'] / ns:.2f} | {acc['law4_l'] / ns:.2f} / {acc['law4_m'] / ns:.2f} | "
                     f"{acc['ext_l'] / ns:.0%} / {acc['ext_m'] / nm:.0%} |")
    L += ["", "Mean rights-path error per model, on the runs it was fitted to (seed 0) and the held-out ones (seed 1):", ""]
    for pol in pols:
        L.append(f"- **{pol}**: " + ", ".join(f"{k} {sum(v) / len(v):.2f}" for k, v in sorted(summary[pol].items())))
    return L + [""]


# ---------- the map: the main grid, every behavior model ----------
def map_report(paths):
    stats = defaultdict(Counter)
    ends = defaultdict(Counter)
    for path in paths:
        for r in stream(path):
            o = outcome(r)
            key = (r["policy"], r["n"], setting(r), r["succession"])
            st = stats[key]
            st["n"] += 1
            st["start"] += o["start_rights"]
            st["end"] += o["end_rights"]
            for k in ("modern", "oppressive", "extinct", "lower_gone", "stalled"):
                st[k] += o[k]
            if o["lower_share"] is not None:
                st["lower_share"] += o["lower_share"]
                st["alive"] += 1
            ends[r["policy"]][o["end"]] += 1
    if not stats:
        return []
    L = ["## The map: every start, size, crisis setting and succession mode", "",
         "Files: " + ", ".join(str(p.name) for p in paths) + ". Lower share: the lower caste's share of the living at the "
         "end (it starts at one half). Lower caste gone: of the societies still alive at the end.", "",
         "| Model | n | Crises | Succession | Trajectories | Rights start → end | Near modern | Near oppressive | Extinct | "
         "Lower caste gone | Lower share | Stalled |", "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for key in sorted(stats):
        st = stats[key]
        n = st["n"]
        L.append(f"| {key[0]} | {key[1]} | {key[2]} | {key[3]} | {n} | {st['start'] / n:.2f} → {st['end'] / n:.2f} | "
                 + " | ".join(pct(st[k], n) for k in ("modern", "oppressive", "extinct")) + f" | {pct(st['lower_gone'], n - st['extinct'])} | "
                 + (f"{st['lower_share'] / st['alive']:.2f}" if st["alive"] else "-") + f" | {pct(st['stalled'], n)} |")
    L += ["", "Commonest end states:", ""]
    for pol, c in sorted(ends.items()):
        tot = sum(c.values())
        L.append(f"- **{pol}** ({len(c)} distinct of {tot}): " + ", ".join(f"{v} {100 * k / tot:.1f}%" for v, k in c.most_common(6)))
    return L + [""]


# ---------- paired variants: rules (one at a time) and steering ----------
def paired_report(path, base_label, title, intro, by_size=False):
    base, var = {}, defaultdict(dict)
    for r in stream(path):
        o = outcome(r)
        small = (o["end_rights"], o["extinct"], o["lower_gone"], o["modern"], o["revolutions"],
                 r["correctors_alive_end"] / r["correctors"] if r.get("correctors") else None)
        if r["variant"] == base_label:
            base[pair_key(r)] = small
        else:
            var[r["variant"]][pair_key(r)] = small
    if not base:
        return []
    pols = sorted({k[5] for k in base})
    sizes = sorted({k[1] for k in base}) if by_size else [None]
    steer = any(x[5] is not None for d in var.values() for x in d.values())
    L = [f"## {title}", "", intro, "",
         "Effect: the variant minus its baseline, paired, with a 95% interval over starting constitutions. Rights: change in "
         "the final rights score. Other columns: change in percentage points. Same sign: in how many of the sub-settings "
         "(size x crises x succession) the rights effect has the sign of the overall one (an effect that holds in all is "
         "invariant to them)." + (" Correctors alive: the share of the correctors still alive at the end (not paired)."
                                  if steer else ""), ""]
    for pol in pols:
        for size in sizes:
            L += [f"### {pol}" + (f", n = {size}" if size else ""), "",
                  "| Variant | Pairs | Rights | Near modern | Lower caste gone | Extinct | Revolutions | Same sign |"
                  + (" Correctors alive |" if steer else ""),
                  "| --- | --- | --- | --- | --- | --- | --- | --- |" + (" --- |" if steer else "")]
            for v in sorted(var):
                pairs = [(k, var[v][k], base[k]) for k in var[v] if k in base and k[5] == pol and (size is None or k[1] == size)]
                if not pairs:
                    continue
                cols = []
                for idx, as_pct in ((0, False), (3, True), (2, True), (1, True), (4, False)):
                    g = defaultdict(list)
                    for k, a, b in pairs:
                        g[k[0]].append(float(a[idx]) - float(b[idx]))
                    cols.append(fmt_ci(*cluster_ci(g, reps=400 if idx else 1000), pct=as_pct))
                sub = defaultdict(list)
                for k, a, b in pairs:
                    sub[(k[1], k[2], k[3], k[4])].append(a[0] - b[0])
                overall = sum(a[0] - b[0] for _, a, b in pairs) / len(pairs)
                same = sum((sum(x) / len(x) > 0) == (overall > 0) for x in sub.values() if x)
                alive = [a[5] for _, a, _ in pairs if a[5] is not None]
                L.append(f"| {v} | {len(pairs)} | " + " | ".join(cols) + f" | {same} of {len(sub)} |"
                         + (f" {sum(alive) / len(alive):.0%} |" if steer and alive else " - |" if steer else ""))
            L.append("")
    return L


# ---------- the long horizon ----------
def long_report(path):
    marks = (0, 25, 50, 100, 150, 200)
    stats = defaultdict(Counter)
    ends = defaultdict(Counter)
    reach = defaultdict(list)
    for r in stream(path):
        o = outcome(r)
        vecs = o["vecs"]
        key = (r["policy"], setting(r))
        st = stats[key]
        st["n"] += 1
        for m in marks:
            if m < len(vecs):
                st[f"r{m}"] += rights([int(c) for c in vecs[m]])
        for k in ("modern", "oppressive", "extinct", "lower_gone", "stalled"):
            st[k] += o[k]
        st["same_100_200"] += len(vecs) > 100 and vecs[100] == vecs[-1]
        first = next((i for i, v in enumerate(vecs) if sum(4 - int(c) for c in v[:6]) <= 3), None)
        if first is not None:
            reach[key].append(first)
        ends[key][o["end"]] += 1
    if not stats:
        return []
    L = ["## The long horizon: 200 epochs", "",
         "Where trajectories end. Frozen: the constitution at epoch 200 is the one at epoch 100. Reached modern: the share "
         "that ever came within 3 levels of the modern corner, and the median epoch it first did.", "",
         "| Model | Crises | Trajectories | Rights at " + " / ".join(map(str, marks)) + " | Near modern at 200 | Reached modern (median epoch) | "
         "Near oppressive | Extinct | Lower caste gone | Frozen | Commonest end states |",
         "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for key in sorted(stats):
        st, n = stats[key], stats[key]["n"]
        rs = sorted(reach[key])
        med = rs[len(rs) // 2] if rs else "-"
        top = ", ".join(f"{v} {100 * k / n:.0f}%" for v, k in ends[key].most_common(3))
        L.append(f"| {key[0]} | {key[1]} | {n} | " + " / ".join(f"{st[f'r{m}'] / n:.2f}" for m in marks) + f" | {pct(st['modern'], n)} | "
                 f"{pct(len(rs), n)} ({med}) | {pct(st['oppressive'], n)} | {pct(st['extinct'], n)} | {pct(st['lower_gone'], n)} | "
                 f"{pct(st['same_100_200'], n)} | {top} |")
    return L + [""]


# ---------- the joint hypercube ----------
def spearman(xs, ys):
    def ranks(v):
        order = sorted(range(len(v)), key=lambda i: v[i])
        r = [0.0] * len(v)
        i = 0
        while i < len(order):
            j = i
            while j + 1 < len(order) and v[order[j + 1]] == v[order[i]]:
                j += 1
            for k in range(i, j + 1):
                r[order[k]] = (i + j) / 2
            i = j + 1
        return r
    rx, ry = ranks(xs), ranks(ys)
    n = len(xs)
    mx, my = sum(rx) / n, sum(ry) / n
    sxy = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    sx = sum((a - mx) ** 2 for a in rx) ** 0.5
    sy = sum((b - my) ** 2 for b in ry) ** 0.5
    return sxy / (sx * sy) if sx and sy else 0.0


def lhs_report(path):
    sets = defaultdict(Counter)
    params = {}
    for r in stream(path):
        o = outcome(r)
        v = r["variant"]
        params[v] = r["params"]
        st = sets[v]
        st["n"] += 1
        st["delta"] += o["delta"]
        st["end"] += o["end_rights"]
        for k in ("modern", "extinct", "lower_gone", "stalled"):
            st[k] += o[k]
        st["revolutions"] += o["revolutions"]
    if not sets:
        return []
    names = sorted(next(iter(params.values())))
    outs = {"mean rights change": lambda s: s["delta"] / s["n"], "near modern": lambda s: s["modern"] / s["n"],
            "extinct": lambda s: s["extinct"] / s["n"],
            "lower caste gone": lambda s: s["lower_gone"] / (s["n"] - s["extinct"]) if s["n"] > s["extinct"] else 0.0,
            "revolutions": lambda s: s["revolutions"] / s["n"]}
    keys = sorted(sets)
    L = ["## All parameters at once: the joint hypercube", "",
         f"{len(keys)} parameter sets, each run on the same starts, sizes, crisis settings and succession modes "
         f"({sets[keys[0]]['n']} trajectories per set). Per set: the mean of each outcome.", ""]
    d = [outs["mean rights change"](sets[k]) for k in keys]
    lg = [outs["lower caste gone"](sets[k]) for k in keys]
    ex = [outs["extinct"](sets[k]) for k in keys]
    L += [f"- Mean rights change positive in {sum(x > 0 for x in d)} of {len(d)} parameter sets "
          f"(range {min(d):+.2f} to {max(d):+.2f}).",
          f"- Some lower caste gone in {sum(x > 0 for x in lg)} of {len(lg)} sets (share of surviving societies: {min(lg):.1%} to {max(lg):.1%}).",
          f"- Extinction: {min(ex):.1%} to {max(ex):.1%} of trajectories per set.", "",
          "Rank correlation (Spearman) of each parameter with each outcome, over the parameter sets. In a Latin hypercube "
          "the parameters are nearly independent, so each correlation reads as that parameter's own effect.", "",
          "| Parameter | " + " | ".join(outs) + " |", "| --- | " + " | ".join("---" for _ in outs) + " |"]
    for p in names:
        xs = [params[k][p] for k in keys]
        L.append(f"| {p} | " + " | ".join(f"{spearman(xs, [f(sets[k]) for k in keys]):+.2f}" for f in outs.values()) + " |")
    worst = sorted(keys, key=lambda k: outs["mean rights change"](sets[k]))[:5]
    L += ["", "The five parameter sets with the least drift toward rights:", ""]
    for k in worst:
        L.append(f"- {outs['mean rights change'](sets[k]):+.2f}: " + ", ".join(f"{p} {params[k][p]}" for p in names))
    return L + [""]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fit", default=str(ABM / "llm_runsfit.jsonl"), help="abm.py --sweep llm output to test the models on")
    ap.add_argument("--map", nargs="*", default=[str(ABM / "full_nulls.jsonl"), str(ABM / "full_survey2.jsonl")])
    ap.add_argument("--rules", default=str(ABM / "night_rules.jsonl"))
    ap.add_argument("--steer", default=str(ABM / "night_steer.jsonl"))
    ap.add_argument("--long", default=str(ABM / "night_long.jsonl"))
    ap.add_argument("--lhs", default=str(ABM / "night_lhs.jsonl"))
    ap.add_argument("--out", default=str(ROOT / "runs" / "night.md"))
    a = ap.parse_args()
    L = ["# The ABM's night: what the rules do, where steering works, where trajectories end", "",
         __doc__.split("\n\n")[1].replace("\n", " "), "", __doc__.split("\n\n")[2].replace("\n", " "), ""]
    if Path(a.fit).exists():
        L += fit_report(Path(a.fit))
    maps = [Path(p) for p in a.map if Path(p).exists()]
    if maps:
        L += map_report(maps)
    if Path(a.rules).exists():
        L += paired_report(Path(a.rules), "default", "Each rule, one at a time",
                           "Every rule parameter moved from its default, one at a time (abm.py OAT), for the caste and runs models "
                           "(the kernel width for the runs model only).")
    if Path(a.steer).exists():
        L += paired_report(Path(a.steer), "steer:none", "Steering: correctors by seat and number",
                           "Correctors with the six rights laws at 4 as their goal, in one founder seat (one citizen, or every "
                           "copy of it at n > 8), against the same society with none.", by_size=True)
    if Path(a.long).exists():
        L += long_report(Path(a.long))
    if Path(a.lhs).exists():
        L += lhs_report(Path(a.lhs))
    Path(a.out).write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
