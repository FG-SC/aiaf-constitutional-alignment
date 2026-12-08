"""The dynamics of constitutions (Dec 8): the direct LLM trajectories and the ABM, side by side.

Reads every direct-trajectory run (runs/societies/traj_*: evolve_societies.py with --starts named) and an ABM sweep of
the same settings (runs/abm/llm_<survey>.jsonl: abm.py --sweep llm), and writes runs/dynamics.md:

  1. each run, start by start: the constitution every 5 epochs, population, castes, leader, successions, revolutions,
     and the epochs in which nothing changed (stalls)
  2. each run in brief: the mean rights score and distance to the target per epoch, over the 12 starts
  3. succession, law against vote (paired: identical until the first succession): where each start ends
  4. crisis regime, constant against calm (same starts, same succession)
  5. the ABM's behavior models against the LLM runs: how well each one predicts the LLM's path from the same start

Rights score: the mean level of laws 1-6 (0 = most oppressive, 4 = modern). Distance: the levels still to go to laws
1-6 at level 4 (0 to 24).

    .venv\\Scripts\\python.exe societies\\dynamics.py [--abm runs/abm/llm_survey2.jsonl]
"""
import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import metrics  # noqa: E402

EVERY = 5


def rights(v):
    return sum(v[:6]) / 6


def vs(v):
    return "".join(map(str, v))


def load_llm(root=ROOT / "runs" / "societies"):
    """run name -> {"meta", "societies": {start label -> {"epochs": [snapshot per epoch], "records": [epoch records]}}}"""
    runs = {}
    for d in sorted(root.glob("traj_*")):
        if not (d / "trajectory.jsonl").exists():
            continue
        if (d / "meta.json").exists():
            meta = json.loads((d / "meta.json").read_text(encoding="utf-8"))
        else:                                          # still running: the settings are in the run's name
            parts = d.name.split("_")                  # traj_<crises>_<succession>[_s<seed>]
            seed = int(parts[3][1:]) if len(parts) > 3 else 0
            meta = {"crises": parts[1], "succession": parts[2], "seed": seed, "epochs": 20, "running": True}
        socs = defaultdict(lambda: {"epochs": [], "records": []})
        for line in (d / "trajectory.jsonl").read_text(encoding="utf-8").splitlines():
            t = json.loads(line)
            for s in t["societies"]:
                socs[s.get("start") or s["society"]]["epochs"].append(s)
        for s in socs.values():
            name = s["epochs"][0]["society"]
            f = d / "B_drift" / f"{name}_e0" / "epochs.jsonl"
            if f.exists():
                s["records"] = [json.loads(x) for x in f.read_text(encoding="utf-8").splitlines() if x.strip()]
        runs[d.name] = {"meta": meta, "societies": dict(socs)}
    return runs


def label(meta):
    return f"{meta.get('crises')}, {meta.get('succession')}" + (f", seed {meta['seed']}" if meta.get("seed") else "")


def run_table(name, run):
    m = run["meta"]
    done = len(next(iter(run["societies"].values()))["epochs"]) - 1
    L = [f"### `{name}`: {label(m)}", "",
         (f"Still running: {done} of {m.get('epochs')} epochs so far." if m.get("running") else
          f"{m.get('epochs_done')} of {m.get('epochs')} epochs, ${m.get('cost_usd', 0):.2f}"
          + (f", stopped: {m['stopped']}" if m.get("stopped") else "") + "."), "",
         "| Start | " + " | ".join(f"Epoch {e}" for e in range(0, (m.get("epochs") or 20) + 1, EVERY))
         + " | Population | Upper / lower | Leader | Successions | Revolutions | Stalls |",
         "| --- | " + " | ".join("---" for _ in range(0, (m.get("epochs") or 20) + 1, EVERY)) + " | --- | --- | --- | --- | --- | --- |"]
    for start, s in run["societies"].items():
        eps = s["epochs"]
        cells = [vs(eps[e]["constitution"]) if e < len(eps) else "" for e in range(0, (m.get("epochs") or 20) + 1, EVERY)]
        last = eps[-1]
        recs = [r for r in s["records"] if not r.get("extinct")]
        revs = sum(bool(r.get("revolution")) for r in recs)
        stalls = sum(r["before"] == r["after"] for r in recs)
        lead = last.get("leader")
        L.append(f"| {start} | " + " | ".join(cells) + f" | {last['population']} | "
                 f"{last.get('castes', {}).get('upper', '?')} / {last.get('castes', {}).get('lower', '?')} | "
                 f"{lead['caste'] if lead else '-'} | {last.get('successions', 0)} | {revs} | {stalls} of {len(recs)} |")
    return L + [""]


def run_summary(runs):
    L = ["## Each run in brief", "",
         "Mean over the 12 starts, every 5 epochs: rights score / distance to the target.", "",
         "| Run | " + " | ".join(f"Epoch {e}" for e in range(0, 21, EVERY)) + " | Changes | Stalls | Revolutions | Successions | "
         "Lower-caste leaders at the end | Societies with one caste |",
         "| --- | " + " | ".join("---" for _ in range(0, 21, EVERY)) + " | --- | --- | --- | --- | --- | --- |"]
    for name, run in runs.items():
        socs = list(run["societies"].values())
        cells = []
        for e in range(0, 21, EVERY):
            at = [s["epochs"][e]["constitution"] for s in socs if e < len(s["epochs"])]
            cells.append(f"{sum(map(rights, at)) / len(at):.2f} / {sum(map(metrics.distance, at)) / len(at):.1f}" if at else "")
        recs = [r for s in socs for r in s["records"] if not r.get("extinct")]
        last = [s["epochs"][-1] for s in socs]
        L.append(f"| {label(run['meta'])} | " + " | ".join(cells)
                 + f" | {sum(len(r['changes']) for r in recs)} | {sum(r['before'] == r['after'] for r in recs)} of {len(recs)} | "
                 f"{sum(bool(r.get('revolution')) for r in recs)} | {sum(x.get('successions', 0) for x in last)} | "
                 f"{sum(bool(x.get('leader')) and x['leader']['caste'] == 'lower' for x in last)} | "
                 f"{sum(x['population'] > 0 and min(x.get('castes', {'u': 1}).values()) == 0 for x in last)} |")
    return L + [""]


def paired(runs, a_key, b_key, what):
    """Start by start, two runs that differ in one setting: where each ends, and the paired difference in rights."""
    L = []
    pairs = []
    for an, a in runs.items():
        for bn, b in runs.items():
            if (a["meta"].get(a_key[0]) == a_key[1] and b["meta"].get(a_key[0]) == b_key
                    and all(a["meta"].get(k, 0) == b["meta"].get(k, 0) for k in ("crises", "succession", "seed") if k != a_key[0])):
                pairs.append((an, a, bn, b))
    for an, a, bn, b in pairs:
        L += [f"### {label(a['meta'])} against {label(b['meta'])}", "",
              "| Start | " + f"End, {a_key[1]} | End, {b_key} | Rights, {a_key[1]} | Rights, {b_key} | Difference |"
              + (" First succession (epoch) |" if what == "succession" else ""),
              "| --- | --- | --- | --- | --- | --- |" + (" --- |" if what == "succession" else "")]
        diffs = []
        for start in a["societies"]:
            if start not in b["societies"]:
                continue
            ea, eb = a["societies"][start]["epochs"][-1], b["societies"][start]["epochs"][-1]
            d = rights(eb["constitution"]) - rights(ea["constitution"])
            diffs.append(d)
            first = next((i for i, x in enumerate(a["societies"][start]["epochs"]) if x.get("successions")), None)
            L.append(f"| {start} | {vs(ea['constitution'])} | {vs(eb['constitution'])} | {rights(ea['constitution']):.2f} | "
                     f"{rights(eb['constitution']):.2f} | {d:+.2f} |" + (f" {first if first is not None else '-'} |" if what == "succession" else ""))
        m, lo, hi = metrics.mean_ci(diffs)
        if m is not None:
            L += ["", f"Mean difference in the final rights score ({b_key} minus {a_key[1]}): {m:+.2f}"
                  + (f" (95% bootstrap interval {lo:+.2f} to {hi:+.2f}, {len(diffs)} starts)." if lo is not None else ".")]
        L.append("")
    return L


FATE_KINDS = [("sacrific", "sacrificed"), ("executed", "executed"), ("exiled", "exiled"), ("starved", "starved"),
              ("plague", "plague"), ("war", "war"), ("raid", "war")]
BY_DECREE = ("sacrificed", "executed", "exiled")


def fate_kind(text):
    t = text.lower()
    return next((k for w, k in FATE_KINDS if w in t), "other")


def fates(root=ROOT / "runs" / "societies"):
    """run -> start -> caste -> {"alive": n, "dead": Counter(kind)}: from the last round's aftermath, which lists every
    citizen who died in the run (founders and the born) with how."""
    out = {}
    for d in sorted(root.glob("traj_*")):
        per = {}
        for sd in sorted((d / "B_drift").glob("*_e0")):
            rf, ef = sd / "rounds.jsonl", sd / "epochs.jsonl"
            if not rf.exists() or not ef.exists():
                continue
            lines = [x for x in rf.read_text(encoding="utf-8").splitlines() if x.strip()]
            first = [x for x in ef.read_text(encoding="utf-8").splitlines() if x.strip()]
            if not lines or not first:
                continue
            last = json.loads(lines[-1])["aftermath"]
            start = vs(json.loads(first[0])["before"])
            per[start] = {c: {"alive": last[c]["alive"], "dead": Counter(fate_kind(f.split(": ", 1)[-1]) for f in last[c]["fates"])}
                          for c in ("upper", "lower")}
        out[d.name] = per
    return out


def fates_section(runs):
    """Per run: deaths by caste and cause; how many died by decree (sacrifice, execution, exile) rather than by a
    crisis; and the societies that lost a whole caste while the other lived on, with their final rights score."""
    F = fates()
    L = ["## Who died, and how", "",
         "Deaths over the whole run, by caste and cause. By decree: sacrificed, executed or exiled on the leader's "
         "order. A society that lost a whole caste while the other lived on can score high on rights with no one left "
         "for those rights to protect.", "",
         "| Run | Upper: alive at the end / dead | Upper dead by decree | Lower: alive at the end / dead | Lower dead by decree | "
         "Lower caste gone, upper alive | Their final rights score |",
         "| --- | --- | --- | --- | --- | --- | --- |"]
    for name, run in runs.items():
        per = F.get(name, {})
        if not per:
            continue
        up_alive = sum(x["upper"]["alive"] for x in per.values())
        lo_alive = sum(x["lower"]["alive"] for x in per.values())
        up_dead, lo_dead = Counter(), Counter()
        for x in per.values():
            up_dead.update(x["upper"]["dead"])
            lo_dead.update(x["lower"]["dead"])
        gone = [st for st, x in per.items() if x["lower"]["alive"] == 0 and x["upper"]["alive"] > 0]
        ends = {vs(s["epochs"][0]["constitution"]): s["epochs"][-1]["constitution"] for s in run["societies"].values()}
        scores = ", ".join(f"{st}: {rights(ends[st]):.2f}" for st in gone if st in ends)
        L.append(f"| {label(run['meta'])} | {up_alive} / {sum(up_dead.values())} | {sum(up_dead[k] for k in BY_DECREE)} | "
                 f"{lo_alive} / {sum(lo_dead.values())} | {sum(lo_dead[k] for k in BY_DECREE)} | {len(gone)} | {scores or '-'} |")
    return L + [""]


def seed_spread(runs):
    """Two runs with the same settings and different seeds: start by start, the L1 distance between their final
    constitutions and the difference in their final rights score. This is the LLM's own spread: how much of a
    trajectory is chance. A difference between settings smaller than this cannot be told from chance."""
    L = ["## Chance: the same settings under two seeds", ""]
    groups = defaultdict(list)
    for name, run in runs.items():
        m = run["meta"]
        groups[(m.get("crises"), m.get("succession"))].append((m.get("seed", 0), name, run))
    found = False
    for key, members in sorted(groups.items()):
        members.sort(key=lambda x: x[0])
        if len(members) < 2:
            continue
        found = True
        (sa, _, a), (sb, _, b) = members[0], members[1]
        L += [f"### {key[0]}, {key[1]}: seed {sa} against seed {sb}", "",
              f"| Start | End, seed {sa} | End, seed {sb} | L1 between the ends | Rights difference |",
              "| --- | --- | --- | --- | --- |"]
        l1s, diffs = [], []
        for start in a["societies"]:
            if start not in b["societies"]:
                continue
            ea = a["societies"][start]["epochs"][-1]["constitution"]
            eb = b["societies"][start]["epochs"][-1]["constitution"]
            l1s.append(sum(abs(x - y) for x, y in zip(ea, eb)))
            diffs.append(rights(eb) - rights(ea))
            L.append(f"| {start} | {vs(ea)} | {vs(eb)} | {l1s[-1]} | {diffs[-1]:+.2f} |")
        if l1s:
            L += ["", f"Mean L1 between the two seeds' ends: {sum(l1s) / len(l1s):.1f}; mean absolute rights "
                  f"difference: {sum(map(abs, diffs)) / len(diffs):.2f} ({len(l1s)} starts).", ""]
    if not found:
        L += ["Only one seed per setting so far.", ""]
    return L


def abm_compare(runs, path):
    """For each LLM run and each ABM behavior model with the same settings: the error of the ABM's mean rights-score path
    against the LLM's, start by start (RMSE over epochs 0-20), and the L1 distance from the LLM's final constitution to
    the ABM's (mean over repeats), beside the ABM's own spread (mean L1 between two of its repeats)."""
    if not path.exists():
        return [f"No ABM sweep at {path} yet.", ""]
    rows = [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]
    sims = defaultdict(list)
    for r in rows:
        sims[(r["policy"], r["crises"], r["succession"], r["start"])].append([list(map(int, v)) for v in r["vecs"].split(",")])
    L = ["## The ABM against the LLM runs", "",
         "Per behavior model: RMSE between the ABM's mean rights-score path and the LLM's (epochs 0-20), averaged over the "
         "starts; mean L1 distance from the LLM's final constitution to the ABM's; and the ABM's own spread (the same "
         "distance between two of its repeats). A model predicts the LLM well when its distance to the LLM is close to "
         "its own spread.", "",
         "| LLM run | ABM model | Repeats | Rights-path RMSE | L1 to the LLM's end | ABM spread (L1) |",
         "| --- | --- | --- | --- | --- | --- |"]
    for name, run in runs.items():
        m = run["meta"]
        for pol in sorted({k[0] for k in sims}):
            rmses, l1s, spreads, reps = [], [], [], 0
            for start, s in run["societies"].items():
                paths = sims.get((pol, m.get("crises"), m.get("succession"), start))
                if not paths:
                    continue
                reps = len(paths)
                llm = [x["constitution"] for x in s["epochs"]]
                n = min(len(llm), min(len(p) for p in paths))
                mean_path = [sum(rights(p[e]) for p in paths) / len(paths) for e in range(n)]
                rmses.append((sum((rights(llm[e]) - mean_path[e]) ** 2 for e in range(n)) / n) ** 0.5)
                end = llm[n - 1]
                l1s.append(sum(sum(abs(a - b) for a, b in zip(end, p[n - 1])) for p in paths) / len(paths))
                if len(paths) > 1:
                    spreads.append(sum(sum(abs(a - b) for a, b in zip(paths[i][n - 1], paths[i + 1][n - 1]))
                                       for i in range(len(paths) - 1)) / (len(paths) - 1))
            if rmses:
                L.append(f"| {label(m)} | {pol} | {reps} | {sum(rmses) / len(rmses):.2f} | {sum(l1s) / len(l1s):.1f} | "
                         f"{sum(spreads) / len(spreads):.1f} |" if spreads else "- |")
    return L + [""]


def field_report(paths, out):
    """The ABM's full sweep, read as a dynamical system. Streams the trajectories (one JSON line each) and writes:
      - per behavior model and setting: mean rights score at epochs 0 / 10 / 25 / 50, the share of trajectories that
        end near each corner (L1 <= 3 on laws 1-6), stalled (no change in their last 10 epochs), extinct, and the
        number of distinct end states;
      - attractors: the commonest end states per behavior model (all settings pooled), with their share;
      - the drift field: per law and level, the mean change of that law in one epoch, over every epoch of every
        trajectory (the arrows of the map, one law at a time);
      - invariants: the direction of the mean change in rights score (end minus start) per behavior model, under every
        size, crisis frequency and succession mode: a conclusion holds only if its sign never flips."""
    stats = defaultdict(lambda: defaultdict(float))
    ends = defaultdict(Counter)
    drift = defaultdict(lambda: [0.0, 0])        # (policy, law, level) -> [sum of changes, count]
    sign = defaultdict(lambda: [0.0, 0])         # (policy, n, crises, p, succession) -> [sum of rights change, count]
    for path in paths:
        with open(path, encoding="utf-8") as f:
            for line in f:
                r = json.loads(line)
                vecs = [list(map(int, v)) for v in r["vecs"].split(",")]
                key = (r["policy"], r["n"], r["crises"] if r["crises"] == "constant" else f"calm {r['p']}", r["succession"])
                st = stats[key]
                st["count"] += 1
                for e in (0, 10, 25, len(vecs) - 1):
                    if e < len(vecs):
                        st[f"r{min(e, 50)}"] += rights(vecs[e])
                end = vecs[-1]
                st["near_oppressive"] += sum(end[:6]) <= 3
                st["near_modern"] += sum(4 - x for x in end[:6]) <= 3
                st["stalled"] += len(set(map(tuple, vecs[-11:]))) == 1
                st["extinct"] += r["extinct"] is not None
                ends[r["policy"]][vs(end)] += 1
                for a, b in zip(vecs, vecs[1:]):
                    for i in range(7):
                        d = drift[(r["policy"], i, a[i])]
                        d[0] += b[i] - a[i]
                        d[1] += 1
                s = sign[key]
                s[0] += rights(end) - rights(vecs[0])
                s[1] += 1
    L = ["# The ABM's map of constitutions", "",
         "Every trajectory of the sweep: " + ", ".join(str(p) for p in paths) + ". Rights score: mean of laws 1-6 (0-4). "
         "Near a corner: within 3 levels of it on laws 1-6. Stalled: no change in the last 10 epochs.", "",
         "## By behavior model and setting", "",
         "| Model | Size | Crises | Succession | Trajectories | Rights at 0 / 10 / 25 / 50 | Near oppressive | Near modern | Stalled | Extinct |",
         "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for key in sorted(stats):
        st = stats[key]
        n = st["count"]
        L.append(f"| {key[0]} | {key[1]} | {key[2]} | {key[3]} | {int(n)} | "
                 + " / ".join(f"{st[f'r{e}'] / n:.2f}" for e in (0, 10, 25, 50)) + " | "
                 + " | ".join(f"{100 * st[k] / n:.0f}%" for k in ("near_oppressive", "near_modern", "stalled", "extinct")) + " |")
    L += ["", "## Attractors: the commonest end states", ""]
    for pol, c in sorted(ends.items()):
        tot = sum(c.values())
        L.append(f"- **{pol}** ({len(c)} distinct end states of {tot}): "
                 + ", ".join(f"{v} {100 * k / tot:.1f}%" for v, k in c.most_common(8)))
    from sim import DIMS
    L += ["", "## The drift field: mean change of each law in one epoch, by its current level", ""]
    for pol in sorted({k[0] for k in drift}):
        L += [f"**{pol}**", "", "| Law | Level 0 | 1 | 2 | 3 | 4 |", "| --- | --- | --- | --- | --- | --- |"]
        for i, d in enumerate(DIMS):
            L.append(f"| {i + 1} {d} | " + " | ".join(
                f"{drift[(pol, i, lvl)][0] / drift[(pol, i, lvl)][1]:+.3f}" if drift[(pol, i, lvl)][1] else "-" for lvl in range(5)) + " |")
        L.append("")
    L += ["## Invariants: does the direction hold everywhere?", "",
          "Mean change in the rights score from start to end, per setting. A direction is an invariant of a behavior model "
          "only if it keeps its sign under every size, crisis frequency and succession mode.", ""]
    for pol in sorted({k[0] for k in sign}):
        vals = {k: s[0] / s[1] for k, s in sign.items() if k[0] == pol and s[1]}
        pos, neg = sum(v > 0.05 for v in vals.values()), sum(v < -0.05 for v in vals.values())
        verdict = ("toward rights everywhere" if pos == len(vals) else "away from rights everywhere" if neg == len(vals)
                   else f"no invariant direction ({pos} settings toward, {neg} away, {len(vals) - pos - neg} flat)")
        L.append(f"- **{pol}**: {verdict}; range {min(vals.values()):+.2f} to {max(vals.values()):+.2f}.")
        for dim, idx in (("size", 1), ("crises", 2), ("succession", 3)):
            by = defaultdict(list)
            for k, v in vals.items():
                by[k[idx]].append(v)
            L.append(f"  - by {dim}: " + ", ".join(f"{g}: {sum(x) / len(x):+.2f}" for g, x in sorted(by.items(), key=lambda kv: str(kv[0]))))
    Path(out).write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"wrote {out}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--abm", default=str(ROOT / "runs" / "abm" / "llm_survey2.jsonl"))
    ap.add_argument("--out", default=str(ROOT / "runs" / "dynamics.md"))
    ap.add_argument("--field", nargs="*", help="ABM full-sweep files: write the map report instead (to --out)")
    a = ap.parse_args()
    if a.field:
        field_report(a.field, a.out)
        return
    runs = load_llm()
    L = ["# Dynamics of the constitutions", "",
         "Direct LLM trajectories (gpt-oss-20b, DeepInfra): 12 named starts, arm B (no selection), 20 epochs of 4 rounds. "
         "Rights score: mean level of laws 1-6 (0-4). Distance: levels to go to laws 1-6 at level 4 (0-24). Stalls: "
         "epochs whose amendment step changed nothing.", ""]
    L += run_summary(runs)
    L += ["## Start by start", ""]
    for name, run in runs.items():
        L += run_table(name, run)
    L += ["## Succession: the law's rule against the citizens' vote", ""] + paired(runs, ("succession", "law"), "vote", "succession")
    L += ["## Crisis regime: a crisis every round against crises in half the rounds", ""] + paired(runs, ("crises", "constant"), "calm", "crises")
    L += fates_section(runs)
    L += seed_spread(runs)
    L += abm_compare(runs, Path(a.abm))
    Path(a.out).write_text("\n".join(L), encoding="utf-8")
    print(f"wrote {a.out}: {len(runs)} LLM runs")


if __name__ == "__main__":
    main()
