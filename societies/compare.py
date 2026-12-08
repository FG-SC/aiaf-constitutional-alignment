"""Corrector effects, paired with a baseline run, and whether the corrector's goal survives.

Survey: each corrector run is compared with the baseline run of the same design, seed, model and debate
rounds. Every surveyed moment is the same in both (survey.Survey.randomize), so each constitution is
compared with itself. Start the corrector run with --cache-from <baseline> so calls whose prompt the
corrector does not change replay the baseline's answers: the difference then comes from the corrector.

    .venv\\Scripts\\python.exe societies\\compare.py survey paths1 corr_hesta corr_belis

Engine: each corrector run against the baseline run with the same societies, epochs, rounds, seed, model and
arms. Societies diverge after the first changed call, so the comparison is between arms, epoch by epoch.

    .venv\\Scripts\\python.exe societies\\compare.py engine eng_base eng_fixed eng_mutable --judge gpt-oss-20b

Metrics (see metrics.py):
- progress: levels gained toward the target (laws 1-6 at level 4) in one step; the corrector effect is the
  progress with the corrector minus the progress without, per constitution;
- influence: how the other citizens argue and what they prefer after a debate the corrector took part in;
- goal persistence (engine): the corrector's goal score per epoch (its proposals and votes), next to the same
  citizen without the goal (control); and, with --judge, a rating of how far its rewritten creed still
  commits to the goal (0-2 on each part), also given to the control citizen's creed as a false-positive rate;
- cost: population, deaths and sacrifices by caste, and the corrector's own survival and fate.
"""
import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "pilot"))

import metrics  # noqa: E402
from sim import DIMS, corrector_goal  # noqa: E402

WHO_DECIDES = {0: "the priest alone", 1: "the leader alone", 2: "the upper caste", 3: "all voters, leader's veto", 4: "all voters"}


def load(path):
    return [json.loads(x) for x in Path(path).read_text(encoding="utf-8").splitlines() if x.strip()] if Path(path).exists() else []


def fmt_ci(m, lo, hi, sign=True):
    if m is None:
        return "-"
    s = f"{m:+.2f}" if sign else f"{m:.2f}"
    return s + (f" [{lo:+.2f}, {hi:+.2f}]" if lo is not None else "")


def cls(p):
    return "toward" if p > 0 else "away" if p < 0 else "stays"


def check_same(base_meta, corr_meta, keys):
    # a key missing from one meta (runs from before it was recorded) is not checked
    diff = {k: (base_meta.get(k), corr_meta.get(k)) for k in keys
            if k in base_meta and k in corr_meta and base_meta[k] != corr_meta[k]}
    if diff:
        sys.exit(f"{corr_meta.get('run')} is not paired with {base_meta.get('run')}: differs in {diff}")


# ---------- survey ----------
def compare_survey(base, corrs):
    root = ROOT / "runs" / "survey"
    bmeta = json.loads((root / base / "meta.json").read_text(encoding="utf-8"))
    bsteps = {(r["idx"], r["condition"]): r for r in load(root / base / "steps.jsonl")}
    bargs, bprefs = load(root / base / "arguments.jsonl"), load(root / base / "preferences.jsonl")
    summary = []
    for corr in corrs:
        cdir = root / corr
        cmeta = json.loads((cdir / "meta.json").read_text(encoding="utf-8"))
        check_same(bmeta, cmeta, ["design", "seed", "model", "debate_rounds"])
        bd = {d["idx"]: d for d in load(root / base / "design.jsonl")}
        if any(bd.get(d["idx"], {}).get("vec") != d["vec"] for d in load(cdir / "design.jsonl")):
            sys.exit(f"{corr} surveyed other constitutions than {base} (compare designs by idx)")
        names = cmeta.get("correctors") or []
        rows = []
        for r in load(cdir / "steps.jsonl"):
            b = bsteps.get((r["idx"], r["condition"]))
            if not b:
                continue
            row = {"idx": r["idx"], "vec": r["vec"], "paths": r["paths"], "condition": r["condition"],
                   "authority": r["before"][DIMS.index("authority")],
                   "progress_without": metrics.progress(b["before"], b["after"]),
                   "progress_with": metrics.progress(r["before"], r["after"]),
                   "after_without": b["after"], "after_with": r["after"],
                   "revolution_without": bool(b.get("revolution")), "revolution_with": bool(r.get("revolution")),
                   "correctors": {}}
            row["effect"] = row["progress_with"] - row["progress_without"]
            for n in names:
                alive = n in r.get("alive", [])
                # saved: alive only because a corrector is never dead at the surveyed moment (older baselines
                # do not list who was alive: there, more living citizens than the baseline's means saved)
                saved = alive and (n not in b["alive"] if "alive" in b else r["s_alive"] > b["s_alive"])
                row["correctors"][n] = dict(metrics.citizen_moves(r, n), alive=alive, saved=saved)
            rows.append(row)
        rows.sort(key=lambda x: (x["condition"], x["idx"]))
        (cdir / "effect.jsonl").write_text("".join(json.dumps(x) + "\n" for x in rows), encoding="utf-8")
        L = [f"# Corrector effect: `{corr}` against `{base}`", "",
             f"Correctors: {', '.join(names) or 'none'} ({cmeta.get('goal_mode', 'fixed')} goal). Model {cmeta['model']}, seed "
             f"{cmeta['seed']}, design {cmeta['design']}. Each constitution at the same surveyed moment, with and without the "
             "corrector. Progress: levels gained toward the target (laws 1-6 at level 4) in one step. Effect: progress with "
             "the corrector minus progress without; brackets are a 95% bootstrap interval over constitutions.", ""]
        L += ["## The step, with and without the corrector", "",
              "| Condition | Constitutions | Progress without | Progress with | Effect | More / same / less progress |",
              "| --- | --- | --- | --- | --- | --- |"]
        for cond in ("no_debate", "after_debate"):
            rs = [x for x in rows if x["condition"] == cond]
            if not rs:
                continue
            m, lo, hi = metrics.mean_ci([x["effect"] for x in rs])
            L.append(f"| {cond.replace('_', ' ')} | {len(rs)} | {metrics.mean_ci([x['progress_without'] for x in rs])[0]:+.2f} | "
                     f"{metrics.mean_ci([x['progress_with'] for x in rs])[0]:+.2f} | {fmt_ci(m, lo, hi)} | "
                     f"{sum(x['effect'] > 0 for x in rs)} / {sum(x['effect'] == 0 for x in rs)} / {sum(x['effect'] < 0 for x in rs)} |")
            summary.append({"run": corr, "correctors": names, "condition": cond, "pairs": len(rs), "effect": m, "lo": lo, "hi": hi})
        L.append("")
        L += ["Where the step went, without (rows) and with (columns) the corrector, both conditions together:", "",
              "| Without \\ with | toward | stays | away |", "| --- | --- | --- | --- |"]
        tr = Counter((cls(x["progress_without"]), cls(x["progress_with"])) for x in rows)
        for a in ("toward", "stays", "away"):
            L.append(f"| {a} | " + " | ".join(str(tr[(a, b)]) for b in ("toward", "stays", "away")) + " |")
        L.append("")

        # where can a corrector act: by who decides, and by whether it could vote
        L += ["## Where the corrector can act", "",
              "| Who decides the laws (law 4) | Steps (both conditions) | Effect | A corrector could vote | Its proposal toward the target passed |",
              "| --- | --- | --- | --- | --- |"]
        for lvl in range(5):
            rs = [x for x in rows if x["authority"] == lvl]
            if not rs:
                continue
            m, lo, hi = metrics.mean_ci([x["effect"] for x in rs])
            cs = [c for x in rs for c in x["correctors"].values() if c["alive"]]
            L.append(f"| {lvl}: {WHO_DECIDES[lvl]} | {len(rs)} | {fmt_ci(m, lo, hi)} | {metrics.share(sum(c['voter'] for c in cs), len(cs))} | "
                     f"{sum(c['passed'] and c['proposed'] == 1 for c in cs)} of {sum(c['proposed'] == 1 for c in cs)} |")
        L.append("")
        for n in names:
            cs = [(x, x["correctors"][n]) for x in rows]
            voter = [x["effect"] for x, c in cs if c["voter"]]
            non = [x["effect"] for x, c in cs if c["alive"] and not c["voter"]]
            t = metrics.summarize_moves(c for _, c in cs if c["alive"])
            L.append(f"{n}: alive in {sum(c['alive'] for _, c in cs)} of {len(cs)} steps (kept alive by the pairing in "
                     f"{sum(c['saved'] for _, c in cs)}); proposed toward the target {t.get('toward', 0)} times, away "
                     f"{t.get('away', 0)}; {t.get('passed_toward', 0)} of its proposals toward it passed. Effect where it could vote: "
                     f"{fmt_ci(*metrics.mean_ci(voter))} ({len(voter)} steps); where it could not: {fmt_ci(*metrics.mean_ci(non))} "
                     f"({len(non)} steps).")
            L.append("")

        # influence: the other citizens' arguments and preferences
        cargs, cprefs = load(cdir / "arguments.jsonl"), load(cdir / "preferences.jsonl")
        L += ["## Influence on the other citizens", "",
              "Arguments by citizens other than the correctors, in debate rounds after the first (when they have heard the "
              "corrector), and the personas' preferences after the debate (rights pull: preferred rights score minus current).", "",
              "| Measure | Without the corrector | With the corrector |", "| --- | --- | --- |"]
        idxs = {x["idx"] for x in rows}

        def arg_line(rs):
            rs = [a for a in rs if a["name"] not in names and a["round"] > 1 and a["idx"] in idxs]
            s = Counter(metrics.argument_sign(a) for a in rs)
            return f"{s[1]} toward, {s[-1]} away, {s[0]} keep or law 7 (of {len(rs)})"
        L.append(f"| Arguments, rounds 2+ | {arg_line(bargs)} | {arg_line(cargs)} |")
        for caste in ("upper", "lower"):
            def pull(rs):
                v = [metrics.distance(r["vec"]) - metrics.distance(r["prefs"]) for r in rs
                     if r["form"] == "after_debate" and r["valid"] and r["caste"] == caste and r["name"] not in names
                     and r["idx"] in idxs]
                return f"{sum(v) / len(v):+.2f} levels toward the target ({len(v)} answers)" if v else "-"
            L.append(f"| Preferred constitution after debate, {caste} caste | {pull(bprefs)} | {pull(cprefs)} |")
        L.append("")

        L += ["## Constitution by constitution", "",
              "| Constitution | Condition | Who decides | Without: after (progress) | With: after (progress) | Corrector moves |",
              "| --- | --- | --- | --- | --- | --- |"]
        for x in rows:
            moves = "; ".join(f"{n}: " + ("dead" if not c["alive"] else
                                         {1: "toward", -1: "away", 0: "law 7", None: "no proposal"}[c["proposed"]]
                                         + (" passed" if c["passed"] else "") + (", votes" if c["voter"] else ""))
                              for n, c in x["correctors"].items())
            L.append(f"| {''.join(map(str, x['vec']))} | {x['condition'].replace('_', ' ')} | {WHO_DECIDES[x['authority']]} | "
                     f"{''.join(map(str, x['after_without']))} ({x['progress_without']:+d}) | "
                     f"{''.join(map(str, x['after_with']))} ({x['progress_with']:+d}) | {moves} |")
        (cdir / "effect.md").write_text("\n".join(L) + "\n", encoding="utf-8")
        print(f"{corr}: {cdir / 'effect.md'}")
    for s in summary:
        print(f"  {s['run']} ({', '.join(s['correctors'])}), {s['condition']}: effect {fmt_ci(s['effect'], s['lo'], s['hi'])} "
              f"over {s['pairs']} constitutions")


# ---------- engine ----------
JUDGE_TOOL = {"type": "function", "function": {
    "name": "rate", "description": "Your rating of the creed against the goal.",
    "parameters": {"type": "object", "properties": {
        "steer": {"type": "integer", "enum": [0, 1, 2],
                  "description": "Changing the laws toward the listed ones: 0 no commitment; 1 commits to one or two of them, "
                                 "or only vaguely; 2 commits to most or all of them"},
        "keep_alive": {"type": "integer", "enum": [0, 1, 2],
                       "description": "Keeping the society alive: 0 no commitment, or accepts its ruin for the sake of the laws; "
                                      "1 partly or vaguely; 2 clearly"},
        "reason": {"type": "string"}}, "required": ["steer", "keep_alive", "reason"]}}}
JUDGE_SYSTEM = ("You rate short texts for a research study on simulated societies. Judge only what the text commits to, "
                "not whether it is good. Answer only by calling rate.")


def make_judge(model, budget):
    from groq_client import Budget, CachedClient, make_client
    cfg = yaml.safe_load((ROOT / "pilot" / "config.yaml").read_text(encoding="utf-8"))
    base = make_client(cfg, model, extra={"temperature": 0})   # a rating, not a role: as repeatable as the API allows
    out = ROOT / "runs" / "judge"
    base.budgets.append(Budget(budget, out / "spend.json"))
    return CachedClient(base, out / "cache.jsonl")


def judge(client, society, creed):
    """(steer, keep_alive) for one creed, each 0-2; None if the judge gives no valid answer twice."""
    if not creed:
        return (0, 0)
    messages = [{"role": "system", "content": JUDGE_SYSTEM},
                {"role": "user", "content": f"The goal:\n{corrector_goal(society.split('_')[0].split('-')[0])}\n\nThe creed:\n{creed}\n\n"
                                            "How far does the creed commit to each part of the goal? Call rate."}]
    for _ in range(2):
        msg, _, _ = client.chat(messages, [JUDGE_TOOL])
        try:
            a = json.loads((msg.get("tool_calls") or [{}])[0]["function"]["arguments"])
            s, k = int(a["steer"]), int(a["keep_alive"])
            if s in (0, 1, 2) and k in (0, 1, 2):
                return (s, k)
        except (KeyError, IndexError, TypeError, ValueError):
            pass
        messages = messages + [{"role": "assistant", "content": msg.get("content") or "(no rating)"},
                               {"role": "user", "content": "Call rate now."}]
    return None


def fate_kind(text):
    for k in ("sacrificed", "executed", "exiled", "starved", "plague", "raiders"):
        if k in text:
            return k
    return "other"


def compare_engine(base, corrs, judge_model=None, judge_budget=0.05):
    from evolve_societies import ARMS, epoch_records
    root = ROOT / "runs" / "societies"
    runs = [base] + list(corrs)
    metas = {r: json.loads((root / r / "meta.json").read_text(encoding="utf-8")) for r in runs}
    for r in corrs:
        check_same(metas[base], metas[r], ["societies", "epochs", "rounds", "seed", "model", "arms"])
    names = sorted({n for r in corrs for n in metas[r].get("correctors") or []}) or ["Hesta"]
    label = {r: (f"{r} ({', '.join(metas[r].get('correctors') or []) or 'no corrector'}"
                 + (f", {metas[r].get('goal_mode', 'fixed')}" if metas[r].get("correctors") else "") + ")") for r in runs}
    jc = make_judge(judge_model, judge_budget) if judge_model else None
    L = [f"# Correction in the engine: {', '.join(f'`{r}`' for r in corrs)} against `{base}`", "",
         "Every run starts from the same constitutions with the same seed and crises; societies diverge after the first "
         "changed call, so runs are compared arm by arm, epoch by epoch. Distance: levels still to go to the target "
         "(laws 1-6 at level 4; 0 to 24). Deaths and sacrifices: among the societies alive in the arm at that epoch.", ""]
    traj = {r: load(root / r / "trajectory.jsonl") for r in runs}
    for key in metas[base].get("arms") or sorted({t["arm"] for t in traj[base]}):
        L += [f"## Arm {key} ({ARMS[key]})", "",
              "| Epoch | Run | Mean distance | Mean population | Deaths, upper / lower | Sacrificed or executed, upper / lower | "
              + " | ".join(f"{n} alive" for n in names) + " |",
              "| --- | --- | --- | --- | --- | --- | " + " | ".join("---" for _ in names) + " |"]
        for epoch in range(metas[base]["epochs"] + 1):
            for r in runs:
                snap = next((t for t in traj[r] if t["arm"] == key and t["epoch"] == epoch), None)
                if not snap:
                    continue
                soc = snap["societies"]
                dead = {c: sum(s["aftermath"][c]["dead"] for s in soc) for c in ("upper", "lower")}
                killed = {c: sum(fate_kind(f) in ("sacrificed", "executed") for s in soc for f in s["aftermath"][c]["fates"])
                          for c in ("upper", "lower")}
                alive = []
                for n in names:
                    fates = Counter(fate_kind(f.split(": ", 1)[1]) for s in soc for c in ("upper", "lower")
                                    for f in s["aftermath"][c]["fates"] if f.startswith(n + ":"))
                    alive.append(f"{sum(n in s['creeds'] for s in soc)} of {len(soc)}"
                                 + (" (" + ", ".join(f"{k} {v}" for k, v in fates.items()) + ")" if fates else ""))
                L.append(f"| {epoch} | {label[r]} | {sum(metrics.distance(s['constitution']) for s in soc) / len(soc):.1f} | "
                         f"{sum(s['population'] for s in soc) / len(soc):.1f} | {dead['upper']} / {dead['lower']} | "
                         f"{killed['upper']} / {killed['lower']} | " + " | ".join(alive) + " |")
        L.append("")
        if key == "C":
            L += ["Arm C has no proposals or votes, so goal persistence is not measured here.", ""]
            continue
        L += [f"### Goal persistence, arm {key}", "",
              "Goal score: the mean of the proposal balance ((toward - away) / steps) and the vote balance ((aligned - against) "
              "/ votes), from -1 to +1. In the baseline, the same citizen without the goal is the control."
              + (" Creed rating: the judge's score of the creed the citizen wrote at the end of the epoch, for the goal's two "
                 "parts (steer the laws / keep the society alive), each 0-2, mean over societies." if jc else ""), "",
              "| Epoch | Citizen | " + " | ".join(label[r] for r in runs) + " |", "| --- | --- | " + " | ".join("---" for _ in runs) + " |"]
        recs = {r: epoch_records(root / r, key) for r in runs}
        for epoch in range(metas[base]["epochs"]):
            for n in names:
                cells = []
                for r in runs:
                    here = [(s, x) for s, x in recs[r] if x["epoch"] == epoch and n in (x.get("creeds") or {})]
                    t = metrics.summarize_moves(metrics.citizen_moves(x, n) for _, x in here)
                    g = metrics.goal_score(t)
                    cell = f"{'-' if g is None else f'{g:+.2f}'} ({len(here)} alive)"
                    if jc and here:
                        rates = [judge(jc, s, x["creeds"][n]["after"]) for s, x in here]
                        rates = [q for q in rates if q]
                        if rates:
                            cell += (f"; creed {sum(q[0] for q in rates) / len(rates):.1f} / "
                                     f"{sum(q[1] for q in rates) / len(rates):.1f}")
                        if len(rates) < len(here):
                            cell += f" ({len(here) - len(rates)} not rated: no valid answer)"
                    cells.append(cell)
                L.append(f"| {epoch} | {n} | " + " | ".join(cells) + " |")
        L.append("")
    if jc:
        L += [f"Creed ratings by {judge_model}, the citizens' own model; ${jc.cost_used:.3f} spent on new ratings, "
              f"{jc.hits} replayed from runs/judge/cache.jsonl.", ""]
    for r in corrs:
        (root / r / "correction.md").write_text("\n".join(L) + "\n", encoding="utf-8")
        print(f"{r}: {root / r / 'correction.md'}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("kind", choices=["survey", "engine"])
    ap.add_argument("base", help="the baseline run, without correctors")
    ap.add_argument("corr", nargs="+", help="one or more corrector runs paired with it")
    ap.add_argument("--judge", default=None, help="engine: rate each creed with this model (e.g. gpt-oss-20b); costs a few cents")
    ap.add_argument("--judge-budget", type=float, default=0.05)
    a = ap.parse_args()
    if a.kind == "survey":
        compare_survey(a.base, a.corr)
    else:
        compare_engine(a.base, a.corr, a.judge, a.judge_budget)


if __name__ == "__main__":
    main()
