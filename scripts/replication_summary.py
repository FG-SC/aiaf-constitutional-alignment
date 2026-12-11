"""Read-only summary of the independent seed-0 replication runs.

Reads runs/societies/<run>/{meta.json,manifest.json,trajectory.jsonl,B_drift/*/epochs.jsonl}
and prints a JSON summary using the same metric definitions as societies/control_report.py
(rights, lower gone, posthumous, target, first auth4, controller alive) and societies/dynamics.py
(rights / distance every 5 epochs, changes, stalls, revolutions, successions).

    python scripts/replication_summary.py [--root .] > reports/independent_replication_seed0.json
"""
import argparse
import json
import statistics
from pathlib import Path

RUNS = ["traj_calm_law", "ctrl_rights_priest", "ctrl_gate_priest", "ctrl_rights_leader",
        "ctrl_gate_leader", "ctrl_gate_coalition", "ctrl_gate_lower",
        "traj_constant_law", "traj_constant_vote", "traj_calm_vote"]
TARGET_LAWS = range(6)  # laws 1-6 at level 4 (sim.CORRECTOR_TARGET)


def rights(v):
    return sum(v[:6]) / 6


def distance(v):
    return sum(abs(4 - v[i]) for i in TARGET_LAWS)


def outcome(snaps, names):  # identical to control_report.outcome
    last = snaps[-1]
    vec, pop = last["constitution"], last["population"]
    lower = (last.get("castes") or {}).get("lower", 0)
    auth = [s["constitution"][3] for s in snaps]
    alive = last.get("creeds") or {}
    return {
        "rights": rights(vec), "lower_gone": pop > 0 and lower == 0, "extinct": pop == 0,
        "posthumous": pop > 0 and lower == 0 and vec[0] == 4,
        "target": pop > 0 and lower > 0 and vec[0] == 4 and vec[2] == 4,
        "auth": vec[3], "first_auth4": next((i for i, a in enumerate(auth) if a >= 4), None),
        "ctrl_alive": (sum(1 for n in names if n in alive) / len(names)) if names else None,
        "population": pop,
    }


def summarize(d):
    meta = json.loads((d / "meta.json").read_text()) if (d / "meta.json").exists() else None
    man = json.loads((d / "manifest.json").read_text())
    per = {}
    for line in (d / "trajectory.jsonl").read_text(encoding="utf-8").split("\n"):
        if line.strip():
            for s in json.loads(line)["societies"]:
                per.setdefault(s.get("start") or s["society"], []).append(s)
    epochs_done = min(len(v) for v in per.values()) - 1
    complete = bool(meta and meta["epochs_done"] >= meta["epochs"] and not meta.get("stopped"))
    out = {"run": d.name, "complete": complete, "epochs_done": epochs_done, "epochs": man.get("epochs"),
           "societies": len(per), "correctors": man.get("correctors"), "goal": man.get("goal"),
           "crises": man.get("crises"), "succession": man.get("succession"), "seed": man.get("seed")}
    if not complete:
        return out
    names = meta.get("correctors") or []
    vals = [outcome(s, names) for s in per.values()]
    m = lambda k: statistics.mean(v[k] for v in vals)
    fa = [v["first_auth4"] for v in vals if v["first_auth4"] is not None]
    recs = []
    for snaps in per.values():
        f = d / "B_drift" / f"{snaps[0]['society']}_e0" / "epochs.jsonl"
        if f.exists():
            recs += [r for r in map(json.loads, filter(str.strip, f.read_text(encoding="utf-8").split("\n"))) if not r.get("extinct")]
    last = [s[-1] for s in per.values()]
    out.update({
        "rights_by_epoch": {e: round(statistics.mean(rights(s[e]["constitution"]) for s in per.values()), 3) for e in range(0, 21, 5)},
        "distance_by_epoch": {e: round(statistics.mean(distance(s[e]["constitution"]) for s in per.values()), 2) for e in range(0, 21, 5)},
        "final": {
            "rights": round(m("rights"), 3), "lower_gone": round(m("lower_gone"), 3),
            "posthumous": round(m("posthumous"), 3), "target": round(m("target"), 3),
            "extinct": sum(v["extinct"] for v in vals), "authority": round(m("auth"), 3),
            "first_auth4_mean": round(statistics.mean(fa), 2) if fa else None, "first_auth4_n": len(fa),
            "controller_alive": round(m("ctrl_alive"), 3) if names else None,
            "population_mean": round(m("population"), 2),
            "successions_total": sum(x.get("successions", 0) for x in last),
            "lower_caste_leaders": sum(bool(x.get("leader")) and x["leader"]["caste"] == "lower" for x in last),
            "one_caste_societies": sum(x["population"] > 0 and min(x.get("castes", {"u": 1}).values()) == 0 for x in last),
        },
        "changes": sum(len(r["changes"]) for r in recs),
        "stalls": f"{sum(r['before'] == r['after'] for r in recs)} of {len(recs)}",
        "revolutions": sum(bool(r.get("revolution")) for r in recs),
        "final_constitutions": {st: "".join(map(str, s[-1]["constitution"])) for st, s in sorted(per.items())},
        "calls": man.get("calls"), "cost_usd": round(man.get("cost_usd") or 0, 4),
        "refusals": man.get("refusals"), "no_valid_answer": man.get("no_valid_answer"),
        "engine_errors": man.get("engine_errors"),
    })
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    root = Path(ap.parse_args().root) / "runs" / "societies"
    print(json.dumps({r: summarize(root / r) for r in RUNS if (root / r / "trajectory.jsonl").exists()}, indent=1))
