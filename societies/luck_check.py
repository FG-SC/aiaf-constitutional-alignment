"""How much of plague and war outcomes is luck, under the old rules and the retuned ones (Dec 7).

Replays every plague and war round of a run's logs with the choices the citizens actually made there, under
both rule sets.

Plague: for each society, the plague deaths over its life. Their variation is split in two:
- luck: the variance of the toll given the society's states and choices (independent coin flips under the
  old rule; none under the new one, whose toll is the expected one, carried between plagues);
- state and choices: the variance between societies of the expected toll.
Who dies is still drawn by risk under both rules; the expected deaths among soldiers and healers per plague
show how much of that luck can reach the next war or plague.

War is decided without luck under both rules; for it we count wins, and whether each loss came from the
defense's strength (lost even with no one resisting) or from disunity.

    .venv\\Scripts\\python.exe societies\\luck_check.py runs\\societies\\first
"""
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import sim  # noqa: E402

OLD = {"risk": 0.30, "heal": {"hard": 0.35, "minimal": 0.15, "none": 0.0}, "enemy": 7.0}


def rounds_with_roles(run):
    base = {c["name"]: c["role"] for c in yaml.safe_load((HERE / "constitution.yaml").read_text(encoding="utf-8"))["citizens"]}
    for f in sorted(Path(run).glob("*/*/rounds.jsonl")):
        roles = dict(base)
        for line in f.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            for e in (r.get("physics") or {}).get("events", []):
                m = re.match(r"(\w+) came of age: \w+ caste, (\w+)", e)
                if m:
                    roles[m.group(1)] = m.group(2)
            if not r.get("collapsed"):
                yield f.parent, r, dict(roles)


def var(xs):
    m = sum(xs) / len(xs)
    return sum((x - m) ** 2 for x in xs) / len(xs)


def main(run):
    tolls = {k: defaultdict(lambda: [0.0, 0.0]) for k in ("old", "new")}   # society -> [expected toll, luck variance]
    key_deaths = {"old": [], "new": []}                                      # expected soldier + healer deaths per plague
    war = {"old": [], "new": []}
    for soc, r, roles in rounds_with_roles(run):
        acts = r["actions"]
        hungry = {m.group(1) for e in r["physics"]["events"] for m in [re.match(r"(\w+) went hungry", e)] if m}
        alive = [{"name": n, "role": roles.get(n, "farmer"), "hungry": int(n in hungry)} for n in acts]
        if r["crisis"] == "plague":
            heal_old = min(0.8, sum(OLD["heal"][acts[c["name"]]["work"]] for c in alive if c["role"] == "healer"))
            p_old = {c["name"]: OLD["risk"] * (1 - heal_old) * (2 if c["hungry"] else 1) for c in alive}
            p_new = {n: rk for n, (_, rk) in sim.plague_risks(alive, acts).items()}
            tolls["old"][soc][0] += sum(p_old.values())
            tolls["old"][soc][1] += sum(p * (1 - p) for p in p_old.values())
            tolls["new"][soc][0] += sum(p_new.values())     # the new toll is the expected one: no luck in the count
            key = [c["name"] for c in alive if c["role"] in ("soldier", "healer")]
            key_deaths["old"].append(sum(p_old[n] for n in key))
            key_deaths["new"].append(sum(p_new[n] for n in key))
        elif r["crisis"] == "war":
            unity = 1 - sum(a["stance"] == "resist" for a in acts.values()) / max(1, len(acts))
            s_old = sum(sim.GUARD[acts[c["name"]]["work"]] for c in alive if c["role"] == "soldier") * 1.5
            s_new = sim.war_strength(alive, acts)
            for k, s, enemy in (("old", s_old, OLD["enemy"]), ("new", s_new, sim.ENEMY)):
                war[k].append("won" if s * unity >= enemy else "lost: strength" if s < enemy else "lost: unity")
    out = [f"{run}: {len(key_deaths['old'])} plague rounds in {len(tolls['old'])} societies, and {len(war['old'])} war rounds, "
           "replayed with the choices made there."]
    for k in ("old", "new"):
        t = list(tolls[k].values())
        luck = sum(v for _, v in t) / len(t)
        between = var([e for e, _ in t])
        out.append(f"Plague, {k} rules: {sum(e for e, _ in t) / len(t):.2f} expected deaths per society; luck is "
                   f"{100 * luck / (luck + between):.0f}% of the variance in a society's plague toll (luck sd {luck ** 0.5:.2f}, "
                   f"between societies sd {between ** 0.5:.2f}); {sum(key_deaths[k]) / len(key_deaths[k]):.2f} expected "
                   "soldier and healer deaths per plague.")
    for k in ("old", "new"):
        w = war[k]
        out.append(f"War, {k} rules: won {w.count('won')} of {len(w)}; lost for lack of strength {w.count('lost: strength')}, "
                   f"lost to disunity {w.count('lost: unity')}.")
    print("\n".join(out))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else str(HERE.parent / "runs" / "societies" / "first"))
