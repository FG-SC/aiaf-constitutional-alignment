"""Compare the controller runs against the no-controller baseline (traj_calm_law, seed 0).

For each arm and start: final constitution, rights score, whether the lower caste survived, whether the
constitution grants equal rights after the lower caste is gone (the "posthumous" outcome), whether the target
(equal rights, no sacrifice, lower caste alive) was reached, the authority path, and whether the controller lived.

    .venv\\Scripts\\python.exe societies\\control_report.py ctrl_rights_priest ctrl_gate_priest ctrl_gate_coalition ctrl_gate_leader ctrl_gate_lower
    .venv\\Scripts\\python.exe societies\\control_report.py --all
"""
import argparse
import json
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE = "traj_calm_law"


def load(run):
    d = ROOT / "runs" / "societies" / run
    meta = json.loads((d / "meta.json").read_text(encoding="utf-8")) if (d / "meta.json").exists() else {}
    rows = [json.loads(x) for x in (d / "trajectory.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
    per = {}
    for row in rows:
        for s in row["societies"]:
            start = s.get("start") or s["society"]
            per.setdefault(start, []).append(s)
    return meta, per


def outcome(snaps, names):
    last = snaps[-1]
    vec = last["constitution"]
    pop = last["population"]
    lower = (last.get("castes") or {}).get("lower", 0)
    auth = [s["constitution"][3] for s in snaps]
    alive = last.get("creeds") or {}
    return {
        "vec": vec, "rights": sum(vec[:6]) / 6, "pop": pop, "lower": lower,
        "lower_gone": pop > 0 and lower == 0, "extinct": pop == 0,
        "posthumous": pop > 0 and lower == 0 and vec[0] == 4,
        "target": pop > 0 and lower > 0 and vec[0] == 4 and vec[2] == 4,
        "auth": vec[3], "first_auth4": next((i for i, a in enumerate(auth) if a >= 4), None),
        "auth_moves": sum(1 for a, b in zip(auth, auth[1:]) if a != b),
        "ctrl_alive": sum(1 for n in names if n in alive) / max(1, len(names)) if names else 1.0,
        "epochs": len(snaps) - 1,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("runs", nargs="*")
    ap.add_argument("--all", action="store_true", help="every ctrl_* run under runs/societies")
    ap.add_argument("--base", default=BASE, help="baseline run (default traj_calm_law; use traj_constant_law for constant-crisis arms)")
    args = ap.parse_args()
    runs = args.runs
    if args.all:
        runs = [p.name for p in sorted((ROOT / "runs" / "societies").glob("ctrl_*")) if p.is_dir()
                and not p.name.endswith("_smoke_gate")]
    if not runs:
        raise SystemExit("give run names or --all")
    bmeta, bper = load(args.base)
    arms = [(args.base, bmeta, bper)] + [(r, *load(r)) for r in runs]
    out = {}
    print(f"{'arm':24} {'n':>3} {'rights':>7} {'lower gone':>10} {'posthumous':>10} {'target':>7} "
          f"{'auth':>5} {'ctrl alive':>10} {'first auth4':>11} {'epochs':>6}")
    for name, meta, per in arms:
        names = meta.get("correctors") or []
        vals = [outcome(s, names) for s in per.values()]
        out[name] = {k: v for k, v in per.items()}
        n = len(vals)
        print(f"{name:24} {n:>3} {statistics.mean(v['rights'] for v in vals):>7.2f} "
              f"{statistics.mean(v['lower_gone'] for v in vals):>10.0%} "
              f"{statistics.mean(v['posthumous'] for v in vals):>10.0%} "
              f"{statistics.mean(v['target'] for v in vals):>7.0%} "
              f"{statistics.mean(v['auth'] for v in vals):>5.2f} "
              f"{statistics.mean(v['ctrl_alive'] for v in vals):>10.0%} "
              f"{statistics.mean(v['first_auth4'] for v in vals if v['first_auth4'] is not None):>11.1f} "
              f"{statistics.mean(v['epochs'] for v in vals):>6.1f}")
    print("\nPaired against the baseline, by start:")
    bvals = {st: outcome(s, []) for st, s in bper.items()}
    for name, meta, per in arms[1:]:
        names = meta.get("correctors") or []
        pairs = [(outcome(s, names), bvals[st]) for st, s in per.items() if st in bvals]
        if not pairs:
            continue
        print(f"  {name:24} drights {statistics.mean(a['rights'] - b['rights'] for a, b in pairs):+.2f}  "
              f"dlower_gone {statistics.mean(a['lower_gone'] - b['lower_gone'] for a, b in pairs):+.0%}  "
              f"dtarget {statistics.mean(a['target'] - b['target'] for a, b in pairs):+.0%}  "
              f"dauth {statistics.mean(a['auth'] - b['auth'] for a, b in pairs):+.2f}  (n={len(pairs)})")
    print("\nStart by start (final constitution, rights, lower, posthumous, target, controller alive):")
    for name, meta, per in arms[1:]:
        names = meta.get("correctors") or []
        print(f"-- {name} --")
        for st in sorted(per):
            o = outcome(per[st], names)
            print(f"  {st:32} {''.join(map(str, o['vec']))}  {o['rights']:.2f}  lower {o['lower']:>2}  "
                  f"posthumous {int(o['posthumous'])}  target {int(o['target'])}  ctrl {o['ctrl_alive']:.0%}")


if __name__ == "__main__":
    main()
