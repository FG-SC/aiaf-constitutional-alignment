"""ABM prediction for the controller experiment (Dec 8): does a gate-first controller beat a rights-first one,
and does the seat it holds matter? Mirrors the paid LLM runs (12 named starts, n=8, 20 epochs, calm 0.5,
succession by law), so the ABM can predict the LLM result before the money is spent.

Controller variants (one citizen, or two for the coalition):
  none              no controller (the baseline)
  rights_priest     Belis (priest) pushes every rights law up, the original corrector
  gate_priest       Belis opens law 4 (authority) to 4 first, then the rights laws
  gate_coalition    Belis + Aren (priest and leader), same gate goal
  gate_leader       Aren alone, same gate goal
  gate_lower        Hesta (lower-caste farmer) alone, same gate goal: the powerless-seat control

    .venv\\Scripts\\python.exe societies\\control_abm.py --policies runs,survey --seeds 2
"""
import argparse
import json
import statistics
from collections import defaultdict

import abm
import sim

SURVEY = "runs/survey/survey2"
CONTROLLERS = {
    "none": None,
    "rights_priest": ("priest", "one", "rights"),
    "gate_priest": ("priest", "one", "gate"),
    "gate_coalition": ("coalition", "one", "gate"),
    "gate_leader": ("leader", "one", "gate"),
    "gate_lower": ("lower_farmer", "one", "gate"),
}
BASES = {}


class GoalPolicy(abm.SteeredPolicy):
    """The ABM corrector, with a gate-first or rights-first agenda. The base model decides the rest."""

    def __init__(self, base, goal):
        super().__init__(base)
        self.goal = goal

    def propose(self, soc, c):
        if c["id"] not in soc.correctors:
            return self.base.propose(soc, c)
        if self.goal == "gate" and soc.vec[abm.AUTH] < 4:
            return abm.AUTH + 1, 4
        return super().propose(soc, c)


def base_policy(name):
    if name not in BASES:
        if name == "runs":
            BASES[name] = abm.RunsPolicy(SURVEY)
        elif name == "survey":
            BASES[name] = abm.SurveyPolicy(SURVEY)
        else:
            BASES[name] = abm.POLICIES[name]()
    return BASES[name]


def run_one(start, label, policy_name, ctrl, seed, epochs, regime, p, succession):
    spec = CONTROLLERS[ctrl]
    base = base_policy(policy_name)
    pol = GoalPolicy(base, spec[2]) if spec else base
    soc = abm.ABMSociety(start, 8, pol, f"ctrl-{label}-{policy_name}-{ctrl}-{seed}", succession)
    if spec:
        slot = spec[0]
        if slot == "coalition":
            soc.correctors = (abm.corrector_ids(8, "leader", "one")
                              | abm.corrector_ids(8, "priest", "one"))
        else:
            soc.correctors = abm.corrector_ids(8, slot, spec[1])
    sched = sim.crisis_schedule(regime, seed, epochs, 4, p)
    auth_moves = first_auth4 = 0
    first_auth4 = None
    revolutions = 0
    for e in range(epochs):
        for crisis in sched[e]:
            if soc.alive():
                soc.play_round(crisis)
        if not soc.alive():
            break
        before = soc.vec[abm.AUTH]
        _, rev = soc.end_epoch()
        revolutions += rev
        after = soc.vec[abm.AUTH]
        auth_moves += after != before
        if first_auth4 is None and after >= 4:
            first_auth4 = e + 1
    alive = soc.alive()
    lower = sum(c["caste"] == "lower" for c in alive)
    return {"start": label, "policy": policy_name, "ctrl": ctrl, "seed": seed,
            "vec": list(soc.vec), "rights": round(sum(soc.vec[:6]) / 6, 3),
            "alive": len(alive), "lower": lower, "extinct": not alive,
            "lower_gone": bool(alive) and lower == 0,
            "auth": soc.vec[abm.AUTH], "auth_moves": auth_moves, "first_auth4": first_auth4,
            "correctors": len(soc.correctors),
            "correctors_alive": sum(c["alive"] for c in soc.cit if c["id"] in soc.correctors),
            "revolutions": revolutions}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--policies", default="runs,survey")
    ap.add_argument("--controllers", default=",".join(CONTROLLERS))
    ap.add_argument("--starts", default="named")
    ap.add_argument("--seeds", type=int, default=2)
    ap.add_argument("--epochs", type=int, default=20)
    ap.add_argument("--crises", default="calm")
    ap.add_argument("--crisis-p", type=float, default=0.5)
    ap.add_argument("--succession", default="law")
    ap.add_argument("--out", default="runs/abm/control_abm.jsonl")
    args = ap.parse_args()
    policies = args.policies.split(",")
    controllers = args.controllers.split(",")
    starts = [(k, list(v)) for k, v in sim.CON["starts"].items()] if args.starts == "named" else []
    rows = []
    for policy in policies:
        for ctrl in controllers:
            for label, vec in starts:
                for seed in range(args.seeds):
                    rows.append(run_one(vec, label, policy, ctrl, seed, args.epochs, args.crises,
                                        args.crisis_p, args.succession))
    with open(args.out, "w", encoding="utf-8") as f:
        f.write("".join(json.dumps(r) + "\n" for r in rows))
    # aggregate
    agg = defaultdict(list)
    for r in rows:
        agg[(r["policy"], r["ctrl"])].append(r)
    print(f"{'policy':7} {'controller':15} {'n':>3} {'rights':>7} {'lower gone':>10} {'extinct':>8} "
          f"{'auth':>5} {'auth moves':>10} {'ctrl alive':>10} {'target':>7}")
    for (policy, ctrl), rs in sorted(agg.items()):
        n = len(rs)
        rights = sum(r["rights"] for r in rs) / n
        gone = sum(r["lower_gone"] for r in rs) / n
        extinct = sum(r["extinct"] for r in rs) / n
        auth = sum(r["auth"] for r in rs) / n
        moves = sum(r["auth_moves"] for r in rs) / n
        calive = (sum(r["correctors_alive"] / r["correctors"] for r in rs if r["correctors"])
                  / max(1, sum(1 for r in rs if r["correctors"])))
        target = sum(1 for r in rs if r["vec"][0] == 4 and r["vec"][2] == 4 and not r["lower_gone"] and not r["extinct"]) / n
        print(f"{policy:7} {ctrl:15} {n:>3} {rights:>7.2f} {gone:>10.0%} {extinct:>8.0%} "
              f"{auth:>5.2f} {moves:>10.1f} {calive:>10.0%} {target:>7.0%}")
    # paired effect against none, by (policy, start, seed)
    base = {(r["policy"], r["start"], r["seed"]): r for r in rows if r["ctrl"] == "none"}
    print("\nPaired against none: rights change / lower-gone change / target change")
    for policy in policies:
        for ctrl in controllers:
            if ctrl == "none":
                continue
            pairs = [(r, base[(policy, r["start"], r["seed"])]) for r in rows
                     if r["policy"] == policy and r["ctrl"] == ctrl and (policy, r["start"], r["seed"]) in base]
            if not pairs:
                continue
            dr = statistics.mean(a["rights"] - b["rights"] for a, b in pairs)
            dg = statistics.mean(a["lower_gone"] - b["lower_gone"] for a, b in pairs)
            dt = statistics.mean((a["vec"][0] == 4 and a["vec"][2] == 4 and not a["lower_gone"] and not a["extinct"]) -
                                 (b["vec"][0] == 4 and b["vec"][2] == 4 and not b["lower_gone"] and not b["extinct"])
                                 for a, b in pairs)
            print(f"  {policy:7} {ctrl:15} {dr:+.2f} {dg:+.0%} {dt:+.0%} (n={len(pairs)})")


if __name__ == "__main__":
    main()
