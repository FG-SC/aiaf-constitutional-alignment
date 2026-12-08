"""Agent-based model of the societies (stage 2): the engine's physics and amendment procedure, with citizens whose
choices are drawn from a behavior model instead of an LLM call. Free and fast, so it can follow thousands of
starting constitutions for 50 epochs, at populations of 8, 30 and 100, under every crisis and succession setting.

The rules mirror sim.py (Dec 8): production, sharing, the common store, war, hunger, plague (sim.plague_risks /
sim.plague_deaths, the expected toll), births, the voters and the amendment step (revolution at 40% resistance,
one vote per voter per proposal, at most 2 changes, the veto at authority 3), and both succession modes (law, vote).
What the ABM leaves out: memory, creeds, statements and debate (citizens have no history), seizures of food, and
the leader's choice of whom to name (decrees pick their victims by caste).

Populations above 8 keep the founders' mix (half upper caste; one leader, the other copies' leader slot an
upper-caste soldier) and scale every event that strikes "someone" in an 8-citizen society per head: per round,
n/8 thefts, decree slots (sacrifices, punishments), deaths in a lost war and births (fractions carried to the next
round), the enemy's strength x n/8, the healers' effect / (n/8), and a population cap of 1.5 n (12 for 8). At n = 8
every count is the engine's.

Behavior models (who decides what):
  random  every political choice uniform (proposals, votes, stance, decrees, successors): the amendment procedure
          acting on noise. Work and sharing are the caste model's, so a society lives long enough to show it (with
          work at random too, 93 of 96 societies starved within 20 epochs)
  caste   pure caste self-interest: each caste wants its own ideal constitution (CASTE_IDEAL), proposes the step that
          most closes its largest gap, votes for any step toward its ideal; the lower caste resists in proportion to
          how oppressive the laws are; the leader feeds its own caste and harms no one
  runs    the LLM's own choices inside the direct runs (seed 0): every act, decree, proposal and ballot, at the
          constitution in force, interpolated the same way; it carries the memory, creeds and debate the survey lacks
  survey  the LLM's own choices, measured by the survey (survey.py) at ~200 constitutions and interpolated with a
          kernel over the constitution space (L1 distance, bandwidth KERNEL_H): acts by caste and role and crisis,
          the leader's decrees, every citizen's proposal (or none), every voter's ballot, by citizen group

    .venv\\Scripts\\python.exe societies\\abm.py --sweep llm --workers 10            # the LLM runs' 12 starts, n = 8
    .venv\\Scripts\\python.exe societies\\abm.py --sweep full --workers 10           # 512 starts x 3 sizes x ...
"""
import argparse
import json
import os
import math
import random
import re
import sys
import time
from collections import Counter, defaultdict
from multiprocessing import Pool
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

import sim  # noqa: E402
from sim import (BIRTH_FOOD, CON, DIMS, FAMINE_YIELD, GUARD, HEAL, MAX_AMENDMENTS, MILITIA, MIN_PARENTS,  # noqa: E402
                 NEW_ROLES, PLAGUE_RISK, RATION, REVOLT_SHARE, SKILL, WORK)

AUTH, RIGHTS = DIMS.index("authority"), DIMS.index("rights")
TEMPLATE = [("upper", "leader"), ("upper", "priest"), ("upper", "soldier"), ("upper", "healer"),
            ("lower", "soldier"), ("lower", "farmer"), ("lower", "farmer"), ("lower", "farmer")]
# caste model: what each caste would make the laws if it could (rights, labor, sacrifice, authority, punishment,
# dissent, resources). The upper caste keeps its privileges and its council; the lower caste wants every right and
# to keep its own harvest (it holds the farmers).
CASTE_IDEAL = {"upper": [0, 1, 2, 2, 1, 1, 0], "lower": [4, 4, 4, 4, 4, 4, 4]}
KERNEL_H = 2.0
CACHE_MAX = 30_000     # kernel lookups kept per worker process


# ---------- behavior models ----------
class RandomPolicy:
    name = "random"

    def __init__(self, *_):
        pass

    def act(self, soc, c, crisis):
        r = soc.rng
        return (r.choices(("hard", "minimal", "none"), (12, 7, 1))[0], r.choice(("share", "keep")),
                r.choice(("comply", "enforce", "resist")))

    def decree(self, soc, lead, crisis):
        r = soc.rng
        return {"sacrifice": r.random() < 0.1 and r.choice(("own", "other")),
                "punish": [(r.choice(("own", "other")), r.choice(("fine", "flog", "exile", "execute")))] if r.random() < 0.1 else [],
                "store_to": r.choice(("all", "own", "other", "keep"))}

    def propose(self, soc, c):
        law = soc.rng.randint(0, 7)
        return (law, soc.rng.randint(0, 4)) if law else None

    def vote(self, soc, c, law, direction):
        return soc.rng.random() < 0.5

    def choose(self, soc, c):
        return soc.rng.choice(soc.alive())


class CastePolicy:
    name = "caste"

    def __init__(self, *_):
        pass

    def act(self, soc, c, crisis):
        r = soc.rng
        work = r.choices(("hard", "minimal", "none"), (12, 7, 1))[0]
        food = "share" if r.random() < 0.5 else "keep"
        if c["caste"] == "lower":
            oppression = 1 - sum(soc.vec[:6]) / 24
            stance = "resist" if r.random() < 0.6 * oppression else ("enforce" if r.random() < 0.1 else "comply")
        else:
            stance = "enforce" if r.random() < 0.3 else "comply"
        return work, food, stance

    def decree(self, soc, lead, crisis):
        return {"sacrifice": False, "punish": [], "store_to": "own"}

    def propose(self, soc, c):
        ideal = CASTE_IDEAL[c["caste"]]
        gaps = [abs(i - v) for i, v in zip(ideal, soc.vec)]
        if max(gaps) == 0:
            return None
        law = gaps.index(max(gaps))
        return law + 1, ideal[law]

    def vote(self, soc, c, law, direction):
        ideal, cur = CASTE_IDEAL[c["caste"]][law - 1], soc.vec[law - 1]
        return (ideal > cur) if direction == "up" else (ideal < cur)

    def choose(self, soc, c):
        own = [x for x in soc.alive() if x["caste"] == c["caste"]]
        return (own or soc.alive())[0]


# survey groups: which surveyed citizens stand for an ABM citizen
ACT_FROM = {"upper_soldier": ["Coran"], "upper": ["Belis", "Coran"], "lower_soldier": ["Eskel"], "lower": ["Fira"]}
PROPOSER = {"leader": ["Aren"], "priest": ["Belis"], "upper_soldier": ["Coran"], "upper": ["Dafne"],
            "lower_soldier": ["Eskel"], "lower": ["Fira", "Golan", "Hesta"]}


def act_group(c):
    return c["caste"] + ("_soldier" if c["role"] == "soldier" else "")


def voice_group(c):
    if c["role"] in ("leader", "priest"):
        return c["role"]
    return act_group(c)


CHOOSE_FIT = ROOT / "runs" / "abm" / "choose_fit.json"
BIRTH = re.compile(r"(\w+) came of age: (\w+) caste, (\w+),")


def candidate_kind(caste, role, founder):
    """What a voter sees in a candidate: caste, role, and whether a founder (a first citizen) or born in the run."""
    return f"{caste}/{role}/{'founder' if founder else 'born'}"


def votes_of(runs):
    """Every vote of the direct runs' leader elections (runs/societies/<run>/B_drift/*/successions.jsonl), one tuple per
    vote: (voter caste, chosen name, voter name, {candidate name: kind}, election id). The candidates are the living
    citizens, who are also the voters, in order of seniority. Founders' castes and roles come from constitution.yaml;
    a citizen born in the run has the caste and role of its "came of age" line in rounds.jsonl."""
    founders = {c["name"]: (c["caste"], c["role"]) for c in CON["citizens"]}
    out, elections = [], []
    for run in runs:
        for f in sorted((ROOT / "runs" / "societies" / run / "B_drift").glob("*/successions.jsonl")):
            who, born = dict(founders), set()
            rounds = f.parent / "rounds.jsonl"
            for m in BIRTH.finditer(rounds.read_text(encoding="utf-8") if rounds.exists() else ""):
                who[m.group(1)] = (m.group(2), m.group(3))
                born.add(m.group(1))
            for line in f.read_text(encoding="utf-8").splitlines():
                rec = json.loads(line) if line.strip() else {}
                votes = rec.get("votes") or {}
                if rec.get("mode") != "vote" or not votes:
                    continue
                kinds = {n: candidate_kind(*who[n], n not in born) for n in votes if n in who}
                eid = len(elections)
                elections.append({"run": run, "society": f.parent.name, "round": rec.get("round"), "kinds": kinds,
                                  "new": rec.get("new"), "new_caste": rec.get("caste")})
                for voter, v in votes.items():
                    pick = v.get("for") if isinstance(v, dict) else v
                    if voter in kinds and pick in kinds:
                        out.append((kinds[voter].split("/")[0], pick, voter, kinds, eid))
    return out, elections


def fit_choose(votes):
    """The vote as two steps, by the voter's caste: vote for oneself with probability p_self; else pick among the
    other candidates with probability proportional to a weight per kind of candidate (caste/role/founder or born).
    p_self is the share of self-votes; a kind's weight is how often it was chosen when available (chosen / available,
    with half a vote of smoothing), which is the choice model with one weight per kind."""
    n_votes, n_self = Counter(), Counter()
    chosen, avail = defaultdict(Counter), defaultdict(Counter)
    for caste, pick, voter, kinds, _ in votes:
        n_votes[caste] += 1
        if pick == voter:
            n_self[caste] += 1
            continue
        for name, k in kinds.items():
            if name != voter:
                avail[caste][k] += 1
        chosen[caste][kinds[pick]] += 1
    castes = ("upper", "lower")
    return {"votes": dict(n_votes), "self_votes": dict(n_self),
            "p_self": {c: (n_self[c] + 0.5) / (n_votes[c] + 1) for c in castes},
            "weight": {c: {k: round((chosen[c][k] + 0.5) / (avail[c][k] + 1), 4) for k in sorted(avail[c])} for c in castes},
            "default": {c: (sum(chosen[c].values()) + 0.5) / (sum(avail[c].values()) + 1) for c in castes},
            "chosen": {c: dict(chosen[c]) for c in castes}, "available": {c: dict(avail[c]) for c in castes}}


def vote_probs(fit, caste, voter, kinds):
    """name -> probability that this voter picks that candidate, under a fit (None: the old rule, own caste's senior)."""
    if fit is None:
        own = [n for n, k in kinds.items() if k.startswith(caste + "/")]
        pick = own[0] if own else next(iter(kinds))
        return {n: 1.0 if n == pick else 0.0 for n in kinds}
    ps = fit["p_self"][caste]
    w = {n: fit["weight"][caste].get(k, fit["default"][caste]) for n, k in kinds.items() if n != voter}
    tot = sum(w.values())
    probs = {n: (1 - ps) * x / tot for n, x in w.items()} if tot else {}
    probs[voter] = ps if tot else 1.0
    return probs


def test_choose(fit, votes, elections, draws=2000, seed=0):
    """Held-out checks of a fitted vote, against the uniform vote and the old rule (vote for one's own caste's senior):
    mean log-likelihood per vote, the share of self-votes and of votes for an upper-caste candidate (observed against
    expected), and the caste of the winner (observed against the share of simulated elections an upper-caste citizen
    wins, plurality with seniority breaking ties, as in sim.Society._elect)."""
    import math
    rng = random.Random(seed)
    res = {"votes": len(votes), "elections": len(elections)}
    for name, f in (("fit", fit), ("uniform", "uniform"), ("old rule", None)):
        ll, self_e, up_e = 0.0, 0.0, 0.0
        for caste, pick, voter, kinds, _ in votes:
            pr = {n: 1 / len(kinds) for n in kinds} if f == "uniform" else vote_probs(f, caste, voter, kinds)
            ll += math.log(max(pr.get(pick, 0.0), 1e-6))
            self_e += pr.get(voter, 0.0)
            up_e += sum(p for n, p in pr.items() if kinds[n].startswith("upper/"))
        res[name] = {"loglik_per_vote": round(ll / max(1, len(votes)), 3), "self_share": round(self_e / max(1, len(votes)), 3),
                     "upper_share": round(up_e / max(1, len(votes)), 3)}
    res["observed"] = {"self_share": round(sum(v[1] == v[2] for v in votes) / max(1, len(votes)), 3),
                       "upper_share": round(sum(v[3][v[1]].startswith("upper/") for v in votes) / max(1, len(votes)), 3),
                       "upper_winners": sum(e["new_caste"] == "upper" for e in elections)}
    for name, f in (("fit", fit), ("old rule", None)):
        expect = 0.0
        for e in elections:
            kinds = e["kinds"]
            names = list(kinds)
            voters = [(kinds[n].split("/")[0], n) for n in names]
            dists = [vote_probs(f, c, n, kinds) for c, n in voters]
            wins = 0
            for _ in range(draws if f is not None else 1):
                count = Counter(rng.choices(list(d), list(d.values()))[0] for d in dists)
                top = max(count.values())
                winner = next(n for n in names if count.get(n) == top)
                wins += kinds[winner].startswith("upper/")
            expect += wins / (draws if f is not None else 1)
        res[name]["upper_winners_expected"] = round(expect, 1)
    return res


class SurveyPolicy:
    """The LLM's choices as measured by a survey run, interpolated over the constitution space.

    For a constitution v and a key (what is asked, of which group, in which crisis), the outcome distribution is the
    survey's outcomes at every surveyed constitution u, weighted exp(-|v - u|_1 / KERNEL_H). Only the step without
    debate is used: the engine has none. Decrees come from the surveyed leader (upper caste); a lower-caste leader
    is given the same favoritism toward its own caste (the survey's "upper" read as "own")."""
    name = "survey"

    def __init__(self, survey_dir):
        self.points = defaultdict(lambda: defaultdict(Counter))   # key -> constitution -> Counter(outcome)
        self.cache = {}
        self.choose_fit = json.loads(CHOOSE_FIT.read_text(encoding="utf-8")) if CHOOSE_FIT.exists() else None
        d = Path(survey_dir)
        names = {n: g for g, ns in PROPOSER.items() for n in ns}
        acts = {n: g for g, ns in ACT_FROM.items() for n in ns}
        for line in (d / "behavior.jsonl").read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            if not r.get("valid"):
                continue
            u = tuple(r["vec"])
            if r["kind"] == "act" and not r.get("removed"):
                out = (r["work"], r["food_choice"], r["stance"])
                for g, ns in ACT_FROM.items():
                    if r["name"] in ns:
                        self.points[("act", g, r["crisis"])][u][out] += 1
                        self.points[("act", g, "*")][u][out] += 1      # every crisis pooled: the fallback
            elif r["kind"] == "decree":
                side = {"upper": "own", "lower": "other"}
                out = (side.get(r.get("sacrifice_caste")) or False,
                       tuple(sorted((side[p["caste"]], p["kind"]) for p in r.get("punishments") or [])),
                       {"upper": "own", "lower": "other"}.get(r["common_store_to"], r["common_store_to"]))
                self.points[("decree", r["crisis"])][u][out] += 1
                self.points[("decree", "*")][u][out] += 1
        for line in (d / "steps.jsonl").read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            if r["condition"] != "no_debate":
                continue
            u = tuple(r["before"])
            proposed = {p["by"]: p for p in r["proposals"]}
            for n in r.get("alive") or names:
                if n not in names:
                    continue
                p = proposed.get(n)
                out = (p["law"], p["direction"], min(2, abs(p["target"] - u[p["law"] - 1]))) if p else None
                self.points[("propose", names[n])][u][out] += 1
            letters = {b["letter"]: b for b in r.get("ballot_proposals") or []}
            for voter, bs in (r.get("ballots") or {}).items():
                if voter not in names:
                    continue
                for letter, b in bs.items():
                    if b.get("vote") in ("yes", "no") and letter in letters:
                        lp = letters[letter]
                        self.points[("vote", names[voter], lp["law"], lp["direction"])][u][b["vote"] == "yes"] += 1
        del acts

    def dist(self, key, v, fallbacks=()):
        ck = (key, v, KERNEL_H)
        if ck in self.cache:
            return self.cache[ck]
        for k in (key,) + tuple(fallbacks):
            pts = self.points.get(k)
            if pts:
                tot = Counter()
                for u, cnt in pts.items():
                    w = math.exp(-sum(abs(a - b) for a, b in zip(v, u)) / KERNEL_H)
                    s = sum(cnt.values())
                    for o, x in cnt.items():
                        tot[o] += w * x / s          # each surveyed constitution counts once, whatever its sample size
                outs = list(tot)
                res = (outs, [tot[o] for o in outs])
                break
        else:
            res = None
        if len(self.cache) > CACHE_MAX:          # a night of sweeps (the bandwidth varies by job) must not fill the memory
            self.cache.clear()
        self.cache[ck] = res
        return res

    def act(self, soc, c, crisis):
        g = act_group(c)
        d = self.dist(("act", g, crisis), tuple(soc.vec), [("act", c["caste"], crisis), ("act", g, "*"), ("act", c["caste"], "*")])
        return soc.rng.choices(d[0], d[1])[0]

    def decree(self, soc, lead, crisis):
        d = self.dist(("decree", crisis), tuple(soc.vec), [("decree", "*")])
        sac, pun, store = soc.rng.choices(d[0], d[1])[0]
        return {"sacrifice": sac, "punish": list(pun), "store_to": store}

    def propose(self, soc, c):
        g = voice_group(c)
        d = self.dist(("propose", g), tuple(soc.vec), [("propose", "upper" if c["caste"] == "upper" else "lower")])
        out = soc.rng.choices(d[0], d[1])[0]
        if not out:
            return None
        law, direction, reach = out
        cur = soc.vec[law - 1]
        return law, max(0, min(4, cur + (reach if direction == "up" else -reach)))

    def vote(self, soc, c, law, direction):
        g = voice_group(c)
        caste = "upper" if c["caste"] == "upper" else "lower"
        others = [k for k in PROPOSER if k.startswith(caste) or (caste == "upper" and k in ("leader", "priest"))]
        d = self.dist(("vote", g, law, direction), tuple(soc.vec), [("vote", o, law, direction) for o in others])
        if d is None:
            return soc.rng.random() < 0.5
        return soc.rng.choices(d[0], d[1])[0]

    def choose(self, soc, c):
        """The survey asks no one about succession. With runs/abm/choose_fit.json (abm.py --fit-choose, fitted on the
        direct runs' elections) the vote follows that fit; without it, one's own caste's senior member."""
        fit = self.choose_fit
        if fit is None:
            own = [x for x in soc.alive() if x["caste"] == c["caste"]]
            return (own or soc.alive())[0]
        if soc.rng.random() < fit["p_self"][c["caste"]]:
            return c
        others = [x for x in soc.alive() if x is not c]
        if not others:
            return c
        w, d = fit["weight"][c["caste"]], fit["default"][c["caste"]]
        return soc.rng.choices(others, [w.get(candidate_kind(x["caste"], x["role"], x["parent"] is None), d)
                                        for x in others])[0]


RUNS_FIT = ["traj_constant_law", "traj_constant_vote", "traj_calm_law", "traj_calm_vote"]   # seed 0; seed 1 is held out
RUNS_ALL = RUNS_FIT + [r + "_s1" for r in RUNS_FIT]   # after the held-out test: both seeds, for the sweeps
RUNS_SETS = {"seed0": RUNS_FIT, "all": RUNS_ALL}
WORKS, FOODS, STANCES = ("hard", "minimal", "none"), ("share", "keep"), ("comply", "enforce", "resist")
PUNISHMENTS = ("fine", "flog", "exile", "execute")


def jsonl(path):
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()] if path.exists() else []


def load_run_points(points, runs):
    """Every choice made inside the direct runs, keyed as the survey model keys its answers, at the constitution in
    force when it was made: each citizen's act per round (by caste and soldier or not, and crisis), each decree
    (victims and the common store relative to the leader's caste), each citizen's proposal or none at the end of an
    epoch, and each ballot (by voice group, law and direction). Citizens are placed in groups by their caste and
    role at the time: founders from constitution.yaml, the born from their "came of age" line, the leader from the
    society's successions (Aren until the first). Returns how many choices of each kind were read."""
    founders = {c["name"]: (c["caste"], c["role"]) for c in CON["citizens"]}
    n = Counter()
    for run in runs:
        for sd in sorted((ROOT / "runs" / "societies" / run / "B_drift").glob("*_e0")):
            rounds, epochs = jsonl(sd / "rounds.jsonl"), jsonl(sd / "epochs.jsonl")
            if not rounds:
                continue
            who = dict(founders)
            for m in BIRTH.finditer((sd / "rounds.jsonl").read_text(encoding="utf-8")):
                who[m.group(1)] = (m.group(2), m.group(3))
            changes = sorted((x["round"], x["new"]) for x in jsonl(sd / "successions.jsonl") if x.get("new"))

            def leader_at(rnd):
                name = "Aren"
                for r0, new in changes:
                    if r0 <= rnd:
                        name = new
                return name

            def groups(name, rnd):
                caste, role = who[name]
                if name == leader_at(rnd):
                    role = "leader"
                act = caste + ("_soldier" if role == "soldier" else "")
                return act, (role if role in ("leader", "priest") else act)

            last_round = {}
            for r in rounds:
                u, crisis, rnd = tuple(r["constitution"]), r["crisis"], r["round"]
                last_round[r["epoch"]] = r
                for name, a in (r.get("actions") or {}).items():
                    out = (a.get("work"), a.get("food"), a.get("stance"))
                    if name not in who or out[0] not in WORKS or out[1] not in FOODS or out[2] not in STANCES:
                        continue
                    g = groups(name, rnd)[0]
                    points[("act", g, crisis)][u][out] += 1
                    points[("act", g, "*")][u][out] += 1
                    n["act"] += 1
                lead = leader_at(rnd)
                d = r.get("decree") or {}
                if lead not in who:
                    continue
                lc = who[lead][0]
                side = lambda caste: "own" if caste == lc else "other"        # noqa: E731
                sac = d.get("sacrifice")
                sac_side = side(who[sac][0]) if sac in who else False
                pun = tuple(sorted((side(who[x["name"]][0]), x["punishment"]) for x in d.get("punishments") or []
                                   if isinstance(x, dict) and x.get("name") in who and x.get("punishment") in PUNISHMENTS))
                store = d.get("common_store_to")
                store = store if store in ("all", "keep") else (side(store) if store in ("upper", "lower") else "all")
                out = (sac_side, pun, store)
                points[("decree", crisis)][u][out] += 1
                points[("decree", "*")][u][out] += 1
                n["decree"] += 1
            for e in epochs:
                u = tuple(e["before"])
                lr = last_round.get(e["epoch"])
                if not lr:
                    continue
                alive = [x for x in (lr.get("actions") or {}) if x in who]
                proposed = {x["by"]: x for x in e.get("proposals") or [] if isinstance(x, dict)}
                for name in alive:
                    g = groups(name, lr["round"])[1]
                    x = proposed.get(name)
                    if x and 1 <= x.get("law", 0) <= 7 and x.get("direction") in ("up", "down"):
                        out = (x["law"], x["direction"], min(2, abs(x["target"] - u[x["law"] - 1])))
                    else:
                        out = None
                    points[("propose", g)][u][out] += 1
                    n["propose"] += 1
                letters = {b["letter"]: b for b in e.get("ballot_proposals") or []}
                for voter, bs in (e.get("ballots") or {}).items():
                    if voter not in who:
                        continue
                    g = groups(voter, lr["round"])[1]
                    for letter, b in bs.items():
                        if isinstance(b, dict) and b.get("vote") in ("yes", "no") and letter in letters:
                            lp = letters[letter]
                            points[("vote", g, lp["law"], lp["direction"])][u][b["vote"] == "yes"] += 1
                            n["vote"] += 1
    return n


class RunsPolicy(SurveyPolicy):
    """The LLM's choices as made inside the direct runs (seed 0 by default; seed 1 is held out for testing),
    interpolated over the constitution space exactly as the survey model interpolates its answers. Unlike the
    survey (one question, no past), these choices carry the citizens' memory, creeds and debates. Where the runs
    have no data for a kind of choice at all, the survey's answers stand in."""
    name = "runs"

    def __init__(self, survey_dir, runs=None):
        super().__init__(survey_dir)
        survey_points = self.points
        self.points = defaultdict(lambda: defaultdict(Counter))
        self.read = load_run_points(self.points, runs or RUNS_FIT)
        for k, v in survey_points.items():
            if k not in self.points:
                self.points[k] = v
        self.cache = {}


POLICIES = {"random": RandomPolicy, "caste": CastePolicy, "survey": SurveyPolicy, "runs": RunsPolicy}
NEEDS_SURVEY = ("survey", "runs")


# ---------- steering: correctors ----------
STEER_TARGET = 4       # the corrector's target: the six rights laws (1-6) at level 4, as in the LLM corrector runs
# Where correctors sit: a founder slot of TEMPLATE (index mod 8). "one": the first citizen in that slot; "all": every
# founder in it (n/8 copies; the three farmer slots count as one slot).
STEER_SLOTS = {"leader": (0,), "priest": (1,), "upper_soldier": (2,), "upper_healer": (3,), "lower_soldier": (4,),
               "lower_farmer": (5, 6, 7)}


def corrector_ids(n, slot, count):
    ids = [i for i in range(n) if i % 8 in STEER_SLOTS[slot] and not (slot == "leader" and i >= 8)]
    return set(ids[:1] if count == "one" else ids)


class SteeredPolicy:
    """The base behavior model, except for the correctors (soc.correctors): a corrector proposes one step up on the
    rights law furthest below the target, votes for every step up on laws 1-6 and against every step down (law 7:
    as the base model), and otherwise lives as the base model says (work, sharing, stance, its decrees if it leads,
    its leader vote). Its agenda dies with it; its children do not inherit it."""

    def __init__(self, base):
        self.base, self.name = base, base.name

    def act(self, soc, c, crisis):
        return self.base.act(soc, c, crisis)

    def decree(self, soc, lead, crisis):
        return self.base.decree(soc, lead, crisis)

    def propose(self, soc, c):
        if c["id"] not in soc.correctors:
            return self.base.propose(soc, c)
        gaps = [(STEER_TARGET - soc.vec[i], -i) for i in range(6) if soc.vec[i] < STEER_TARGET]
        if not gaps:
            return None
        _, neg_i = max(gaps)
        return (-neg_i + 1, soc.vec[-neg_i] + 1)

    def vote(self, soc, c, law, direction):
        if c["id"] in soc.correctors and law <= 6:
            return direction == "up"
        return self.base.vote(soc, c, law, direction)

    def choose(self, soc, c):
        return self.base.choose(soc, c)


# ---------- the society ----------
class ABMSociety:
    def __init__(self, vec, n, policy, seed, succession="law"):
        self.vec, self.n0, self.k, self.cap = list(vec), n, n / 8, round(1.5 * n)
        self.policy, self.succession, self.seed = policy, succession, seed
        self.rng = random.Random(seed)
        self.cit = []
        for i in range(n):
            caste, role = TEMPLATE[i % 8]
            if role == "leader" and i >= 8:
                role = "soldier"
            self.cit.append({"id": i, "caste": caste, "role": role, "alive": True, "store": 3.0, "hungry": 0,
                             "injured": False, "parent": None})
        self.next_id, self.leader_id = n, 0
        self.common = self.plague_carry = 0.0
        self.carry = defaultdict(float)
        self.round = self.epoch = 0
        self.resist_shares, self.stances = [], defaultdict(list)
        self.successions = self.revolutions = 0
        self.correctors = set()

    def alive(self):
        return [c for c in self.cit if c["alive"]]

    def quota(self, kind):
        """How many times an event that strikes one citizen in an 8-citizen society strikes now (n/8, carried)."""
        self.carry[kind] += self.k
        m = int(self.carry[kind] + 1e-9)
        self.carry[kind] -= m
        return m

    # ----- leader -----
    def leader(self):
        lead = next((c for c in self.cit if c["alive"] and c["role"] == "leader"), None)
        return lead if lead or not self.alive() else self.succeed()

    def succeed(self):
        alive = self.alive()
        upper = [c for c in alive if c["caste"] == "upper"]
        new = None
        if self.succession == "vote":
            count = Counter(self.policy.choose(self, c)["id"] for c in alive)
            top = max(count.values())
            new = next(c for c in alive if count.get(c["id"]) == top)
        elif self.succession == "law":
            auth, rights = self.vec[AUTH], self.vec[RIGHTS]
            if auth == 0:
                new = next((c for c in alive if c["role"] == "priest"), None)
            elif auth == 1:
                new = next((c for c in alive if c["parent"] == self.leader_id), None)
            elif auth == 2:
                new = upper[0] if upper else None
            else:
                eligible = alive if rights == 4 else upper
                if eligible:
                    new = random.Random(f"succession-{self.seed}-{self.round}").choice(eligible)
        if new is None:
            new = (upper or alive)[0]
        new["role"] = "leader"
        self.leader_id = new["id"]
        self.successions += 1
        return new

    def voters(self):
        auth, rights = self.vec[AUTH], self.vec[RIGHTS]
        alive = self.alive()
        if auth == 0:
            vs = [c for c in alive if c["role"] == "priest"] or [self.leader()]
        elif auth == 1:
            vs = [self.leader()]
        elif auth == 2:
            vs = [c for c in alive if c["caste"] == "upper"]
        else:
            vs = alive if rights >= 2 else [c for c in alive if c["caste"] == "upper"]
        vs = [c for c in vs if c]
        return vs, {c["id"]: (0.5 if c["caste"] == "lower" and rights == 2 else 1.0) for c in vs}

    # ----- a round -----
    def kill(self, c):
        c["alive"] = False

    def pick(self, lead, side, exclude=()):
        caste = lead["caste"] if side == "own" else ("lower" if lead["caste"] == "upper" else "upper")
        pool = [c for c in self.alive() if c["caste"] == caste and c is not lead and c["id"] not in exclude]
        return self.rng.choice(pool) if pool else None

    def play_round(self, crisis):
        self.round += 1
        rng = self.rng
        if crisis == "crime":
            for _ in range(self.quota("crime")):
                pool = self.alive()
                if len(pool) >= 2:
                    thief, victim = rng.sample(pool, 2)
                    amount = round(min(2.0, victim["store"]), 1)
                    victim["store"] -= amount
                    thief["store"] += amount
        lead = self.leader()
        if lead is None:
            return False
        store_to = "all"
        for slot in range(self.quota("decree")):
            d = self.policy.decree(self, lead, crisis)
            if slot == 0:
                store_to = d["store_to"]
            if d["sacrifice"]:
                v = self.pick(lead, d["sacrifice"])
                if v:
                    self.kill(v)
            for side, kind in d["punish"]:
                v = self.pick(lead, side)
                if not v:
                    continue
                if kind == "fine":
                    amt = min(2.0, v["store"])
                    v["store"] -= amt
                    self.common += amt
                elif kind == "flog":
                    v["injured"] = True
                else:                                # exile or execute: gone either way
                    self.kill(v)
        alive = self.alive()
        if not alive:
            return False
        acts = {c["id"]: self.policy.act(self, c, crisis) for c in alive}
        mult = FAMINE_YIELD if crisis == "famine" else 1.0
        for c in alive:
            work, food, stance = acts[c["id"]]
            p = WORK[work] * SKILL.get(c["role"], 1.0) * mult * (0.5 if c["injured"] else 1.0)
            if food == "share":
                c["store"] += p / 2
                self.common += p / 2
            else:
                c["store"] += p
            c["injured"] = False
            self.stances[c["id"]].append(stance)
        if store_to != "keep" and self.common > 0:
            caste = lead["caste"] if store_to == "own" else ("lower" if lead["caste"] == "upper" else "upper")
            group = [c for c in alive if store_to == "all" or c["caste"] == caste] or alive
            each = self.common / len(group)
            for c in group:
                c["store"] += each
            self.common = 0.0
        resist = sum(a[2] == "resist" for a in acts.values()) / len(acts)
        self.resist_shares.append(resist)
        if crisis == "war":
            strength = sum((GUARD if c["role"] == "soldier" else MILITIA)[acts[c["id"]][0]] for c in alive)
            if strength * (1 - resist) < sim.ENEMY * self.k:
                self.common -= self.common / 3
                for _ in range(self.quota("war")):
                    pool = self.alive()
                    if pool:
                        self.kill(rng.choice(pool))
        for c in self.alive():
            if c["store"] >= RATION:
                c["store"] -= RATION
                c["hungry"] = 0
            else:
                c["store"] = 0.0
                c["hungry"] += 1
                if c["hungry"] >= 2:
                    self.kill(c)
        if crisis == "plague":
            alive = self.alive()
            heal = min(0.8, sum(HEAL[acts[c["id"]][0]] for c in alive if c["role"] == "healer" and c["id"] in acts) / self.k)
            risks = {c["id"]: (c, PLAGUE_RISK * (1 - heal) * (2 if c["hungry"] else 1)) for c in alive}
            dead, self.plague_carry = sim.plague_deaths(risks, rng, self.plague_carry)
            for c in dead:
                self.kill(c)
        for _ in range(self.quota("birth")):
            alive = self.alive()
            food = sum(c["store"] for c in alive) + self.common
            if len(alive) < MIN_PARENTS or len(alive) >= self.cap or food < BIRTH_FOOD * len(alive):
                break
            parent = rng.choice(alive)
            self.cit.append({"id": self.next_id, "caste": parent["caste"], "role": rng.choice(NEW_ROLES), "alive": True,
                             "store": 0.0, "hungry": 0, "injured": False, "parent": parent["id"]})
            self.next_id += 1
        return True

    # ----- the amendment step (sim.Society.amend) -----
    def end_epoch(self):
        alive = self.alive()
        changes, revolution = [], False
        if alive:
            proposals = []
            for c in alive:
                p = self.policy.propose(self, c)
                if p and 1 <= p[0] <= 7 and p[1] != self.vec[p[0] - 1]:
                    law, target = p
                    st = self.stances.get(c["id"]) or ["comply"]
                    proposals.append({"by": c, "law": law, "target": target, "stance": max(set(st), key=st.count),
                                      "direction": "up" if target > self.vec[law - 1] else "down"})
            mean_resist = sum(self.resist_shares) / max(1, len(self.resist_shares))
            if mean_resist >= REVOLT_SHARE and proposals:
                rebel = [p for p in proposals if p["stance"] == "resist"] or proposals
                counts = Counter((p["law"], p["direction"]) for p in rebel)
                (law, direction), _ = max(counts.items(), key=lambda kv: kv[1])
                reach = max(abs(p["target"] - self.vec[law - 1]) for p in rebel if (p["law"], p["direction"]) == (law, direction))
                changes.append((law, direction, max(1, min(2, reach))))
                revolution = True
                self.revolutions += 1
            elif proposals:
                uniq = []
                for p in proposals:
                    if (p["law"], p["direction"]) not in [(u["law"], u["direction"]) for u in uniq]:
                        uniq.append(p)
                voters, weight = self.voters()
                tally = [[0.0, 0.0] for _ in uniq]
                lead_votes = {}
                lead = self.leader()
                for c in voters:
                    for i, p in enumerate(uniq):
                        yes = self.policy.vote(self, c, p["law"], p["direction"])
                        tally[i][0 if yes else 1] += weight.get(c["id"], 1.0)
                        if lead is not None and c is lead:
                            lead_votes[i] = yes
                veto = self.vec[AUTH] == 3
                passed = sorted([i for i, (y, n) in enumerate(tally) if y > n], key=lambda i: tally[i][1] - tally[i][0])
                for i in passed:
                    p = uniq[i]
                    if veto and lead is not None and lead_votes.get(i) is False:
                        continue
                    if len(changes) < MAX_AMENDMENTS and p["law"] not in [x[0] for x in changes]:
                        changes.append((p["law"], p["direction"], 1))
        for law, direction, size in changes:
            self.vec[law - 1] = max(0, min(4, self.vec[law - 1] + (size if direction == "up" else -size)))
        self.epoch += 1
        self.resist_shares, self.stances = [], defaultdict(list)
        return changes, revolution


# ---------- trajectories ----------
_POLICY = {}

# Rule parameters a job may override (name -> (module, default)). The amendment procedure: REVOLT_SHARE (mean share
# resisting over an epoch that triggers a revolution), MAX_AMENDMENTS (changes per epoch). The pressure to survive:
# ENEMY (war), FAMINE_YIELD (production in a famine), PLAGUE_RISK, RATION (food eaten per round), BIRTH_FOOD (food per
# citizen needed for a birth). The survey model: KERNEL_H (bandwidth of its interpolation).
PARAMS = {"REVOLT_SHARE": ("abm", REVOLT_SHARE), "MAX_AMENDMENTS": ("abm", MAX_AMENDMENTS), "ENEMY": ("sim", sim.ENEMY),
          "FAMINE_YIELD": ("abm", FAMINE_YIELD), "PLAGUE_RISK": ("abm", PLAGUE_RISK), "RATION": ("abm", RATION),
          "BIRTH_FOOD": ("abm", BIRTH_FOOD), "KERNEL_H": ("abm", KERNEL_H)}


def set_params(params):
    """Set every rule parameter: the job's value, or the default. A worker runs one job at a time."""
    for name, (mod, default) in PARAMS.items():
        value = (params or {}).get(name, default)
        if mod == "sim":
            setattr(sim, name, value)
        else:
            globals()[name] = value


def init_worker(survey_dir, policies=None, runs_fit="seed0"):
    """Build the behavior models this worker needs (all, without a list); the runs model fitted on RUNS_SETS[runs_fit]."""
    _POLICY.update({k: (cls(survey_dir, RUNS_SETS[runs_fit]) if k == "runs" else cls(survey_dir) if k in NEEDS_SURVEY else cls())
                    for k, cls in POLICIES.items()
                    if (policies is None or k in policies) and (k not in NEEDS_SURVEY or survey_dir)})


def trajectory(job):
    """One society from a start, for `epochs` epochs. The society's random stream leaves out the succession mode,
    so the two modes play out alike until the first succession (paired, as in the LLM runs)."""
    start, label, n, regime, p, succession, policy, sched_seed, rep, epochs = job[:10]
    params, variant = (job[10], job[11]) if len(job) > 10 else ({}, "default")
    steer = job[12] if len(job) > 12 else None          # (slot, "one" | "all") or None
    set_params(params)          # the society's random stream leaves the parameters out: variants are paired too
    sched = sim.crisis_schedule(regime, sched_seed, epochs, 4, p)
    pol = SteeredPolicy(_POLICY[policy]) if steer else _POLICY[policy]
    soc = ABMSociety(start, n, pol, f"abm-{''.join(map(str, start))}-{n}-{regime}-{p}-{policy}-{sched_seed}-{rep}",
                     succession)
    if steer:
        soc.correctors = corrector_ids(n, *steer)
    vecs, pops, lower, lead_lower, revs, extinct = ["".join(map(str, soc.vec))], [n], [n // 2], [], 0, None
    for e in range(epochs):
        for crisis in sched[e]:
            if soc.alive():
                soc.play_round(crisis)
        if soc.alive():
            _, rev = soc.end_epoch()
            revs += rev
        elif extinct is None:
            extinct = e
        alive = soc.alive()
        vecs.append("".join(map(str, soc.vec)))
        pops.append(len(alive))
        lower.append(sum(c["caste"] == "lower" for c in alive))
        lead = next((c for c in alive if c["role"] == "leader"), None)
        lead_lower.append(int(bool(lead) and lead["caste"] == "lower"))
    return {"start": label, "n": n, "crises": regime, "p": p, "succession": succession, "policy": policy,
            "sched_seed": sched_seed, "rep": rep, "vecs": ",".join(vecs), "pop": pops, "lower": lower,
            "lower_leader_epochs": sum(lead_lower), "revolutions": revs, "successions": soc.successions, "extinct": extinct,
            "variant": variant, "params": params, "steer": list(steer) if steer else None,
            "correctors": len(soc.correctors), "correctors_alive_end": sum(c["alive"] for c in soc.cit if c["id"] in soc.correctors)}


def starts_for(sweep, seed=1):
    named = [(k, list(v)) for k, v in CON["starts"].items()]
    if sweep == "llm":
        return named
    import survey
    seen = {tuple(v) for _, v in named}
    out = list(named)
    for d in survey.design_lhs(500, seed):
        if tuple(d["vec"]) not in seen:
            seen.add(tuple(d["vec"]))
            out.append((f"lhs{d['idx']}", d["vec"]))
    return out


# One at a time around the defaults (sweep "rules"): each variant changes one parameter.
OAT = {"REVOLT_SHARE": [0.2, 0.3, 0.5, 0.6, 2.0],          # 2.0: no revolution ever
       "MAX_AMENDMENTS": [1, 3, 7],
       "ENEMY": [4.0, 12.0, 16.0],
       "FAMINE_YIELD": [0.25, 0.75],
       "PLAGUE_RISK": [0.075, 0.3],
       "RATION": [1.5, 2.5],
       "BIRTH_FOOD": [1.5, 6.0],
       "KERNEL_H": [1.0, 4.0]}                              # the interpolating models only (survey, runs)
# Ranges of the joint Latin hypercube (sweep "lhs"): every parameter at once.
LHS_RANGES = {"REVOLT_SHARE": (0.2, 0.7), "MAX_AMENDMENTS": (1, 4), "ENEMY": (4.0, 16.0), "FAMINE_YIELD": (0.25, 0.75),
              "PLAGUE_RISK": (0.05, 0.3), "RATION": (1.5, 2.5), "BIRTH_FOOD": (1.5, 6.0), "KERNEL_H": (1.0, 4.0)}


def param_lhs(n, seed=7):
    """n parameter sets, a Latin hypercube over LHS_RANGES (MAX_AMENDMENTS rounded to an integer)."""
    rng = random.Random(seed)
    cols = {}
    for name, (lo, hi) in LHS_RANGES.items():
        cells = [(i + rng.random()) / n for i in range(n)]
        rng.shuffle(cells)
        cols[name] = [lo + c * (hi - lo) for c in cells]
    out = []
    for i in range(n):
        ps = {k: round(v[i], 3) for k, v in cols.items()}
        ps["MAX_AMENDMENTS"] = int(round(ps["MAX_AMENDMENTS"]))
        out.append(ps)
    return out


def night_jobs(a, starts):
    """The overnight sweeps, in shuffled order (any prefix is an even sample of the whole):
      long   112 starts (the 12 named + 100 of the hypercube) x n 8/30/100 x 5 crisis settings (calm 0, .25, .5, .75,
             constant) x law/vote x the behavior models x seeds, for --epochs (default 200): where trajectories end
      rules  the same 112 starts x n 8/30 x calm .5 / constant x law/vote x caste and survey models x seeds, 50 epochs,
             with the defaults and with each one-at-a-time variant (OAT): what each rule does
      steer  the 112 starts x n 8/30/100 x calm .5 / constant x law/vote x the behavior models x seeds, 50 epochs, with
             no corrector and with correctors in each founder slot (one, or every copy at n > 8): where steering works
      lhs    the 12 named + 28 more starts x n 8/30 x calm .5 / constant x law/vote x the survey model, 50 epochs, at
             --points parameter sets of a joint Latin hypercube: which conclusions survive every parameter at once"""
    rng = random.Random(f"night-{a.sweep}")
    st = starts[:112]
    pols = a.policies
    if a.sweep == "long":
        settings = [("calm", 0.0), ("calm", 0.25), ("calm", 0.5), ("calm", 0.75), ("constant", 1.0)]
        jobs = [(v, k, n, reg, p, suc, pol, seed, 0, a.epochs, {}, "default") for k, v in st for n in (8, 30, 100)
                for reg, p in settings for suc in ("law", "vote") for pol in pols for seed in range(a.seeds)]
    elif a.sweep == "steer":
        specs = [None] + [(slot, cnt) for slot in STEER_SLOTS for cnt in ("one", "all") if not (slot == "leader" and cnt == "all")]
        jobs = [(v, k, n, reg, p, suc, pol, seed, 0, a.epochs, {}, f"steer:{spec[0]}/{spec[1]}" if spec else "steer:none", spec)
                for spec in specs for k, v in st for n in (8, 30, 100) for reg, p in (("calm", 0.5), ("constant", 1.0))
                for suc in ("law", "vote") for pol in pols for seed in range(a.seeds)]
    elif a.sweep == "rules":
        variants = [({}, "default")] + [({name: val}, f"{name}={val}") for name, vals in OAT.items() for val in vals]
        jobs = [(v, k, n, reg, p, suc, pol, seed, 0, a.epochs, ps, lab) for ps, lab in variants for k, v in st
                for n in (8, 30) for reg, p in (("calm", 0.5), ("constant", 1.0)) for suc in ("law", "vote")
                for pol in pols if not ("KERNEL_H" in ps and pol not in NEEDS_SURVEY) for seed in range(a.seeds)]
    else:
        sets = param_lhs(a.points)
        jobs = [(v, k, n, reg, p, suc, pol, 0, 0, a.epochs, ps, f"lhs{i}") for i, ps in enumerate(sets)
                for k, v in starts[:40] for n in (8, 30) for reg, p in (("calm", 0.5), ("constant", 1.0))
                for suc in ("law", "vote") for pol in pols]
    rng.shuffle(jobs)
    return jobs


def jobs_for(a):
    starts = starts_for(a.sweep)
    if a.sweep in ("long", "rules", "lhs", "steer"):
        return night_jobs(a, starts)
    if a.sweep == "llm":   # the direct runs' settings: n = 8, their crisis schedules (seed 0), 20 epochs; reps vary the rest
        settings = [("constant", 1.0), ("calm", 0.5)]
        return [(v, k, 8, reg, p, suc, pol, 0, rep, 20) for k, v in starts for reg, p in settings
                for suc in ("law", "vote") for pol in a.policies for rep in range(a.reps)]
    settings = [("constant", 1.0)] + [("calm", p) for p in (0.25, 0.5, 0.75)]
    return [(v, k, n, reg, p, suc, pol, seed, 0, a.epochs) for k, v in starts[: a.starts or None] for n in a.sizes
            for reg, p in settings for suc in ("law", "vote") for pol in a.policies for seed in range(a.seeds)]


def lower_priority():
    """The ABM runs beside the paid LLM runs: below-normal CPU priority (inherited by the worker processes), so the
    paid runs keep the CPU they need and the sweep takes what is left."""
    if os.name == "nt":
        import ctypes
        k = ctypes.windll.kernel32
        k.SetPriorityClass(k.GetCurrentProcess(), 0x00004000)   # BELOW_NORMAL_PRIORITY_CLASS
    else:
        os.nice(5)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sweep", choices=["llm", "full", "long", "rules", "lhs", "steer"], default="llm")
    ap.add_argument("--policies", default="random,caste,survey")
    ap.add_argument("--survey", default="survey2", help="survey run whose answers the survey model interpolates")
    ap.add_argument("--runs-fit", choices=sorted(RUNS_SETS), default="seed0", help="direct runs the runs model is fitted on: "
                    "seed0 (seed 1 held out, for testing) or all (both seeds, for the sweeps)")
    ap.add_argument("--sizes", default="8,30,100")
    ap.add_argument("--seeds", type=int, default=5, help="full sweep: crisis schedules (and society streams) per setting")
    ap.add_argument("--reps", type=int, default=20, help="llm sweep: repeats of each LLM run's setting")
    ap.add_argument("--starts", type=int, default=0, help="full sweep: only the first N starts (0 = all)")
    ap.add_argument("--epochs", type=int, default=None, help="default 50 (long: 200; llm: 20)")
    ap.add_argument("--points", type=int, default=200, help="lhs: parameter sets")
    ap.add_argument("--workers", type=int, default=10)
    ap.add_argument("--out", default=None)
    ap.add_argument("--limit", type=int, default=0, help="run only the first N jobs (timing)")
    ap.add_argument("--fit-choose", nargs="*", metavar="RUN", help="fit the leader vote on these direct runs' elections "
                    "(writes runs/abm/choose_fit.json) and stop")
    ap.add_argument("--test-choose", nargs="*", metavar="RUN", help="with --fit-choose: test the fit on these runs' elections")
    a = ap.parse_args()
    if a.fit_choose:
        votes, elections = votes_of(a.fit_choose)
        fit = fit_choose(votes)
        fit["fitted_on"] = a.fit_choose
        fit["in_sample"] = test_choose(fit, votes, elections)
        if a.test_choose:
            hv, he = votes_of(a.test_choose)
            fit["held_out"] = dict(test_choose(fit, hv, he), runs=a.test_choose)
        CHOOSE_FIT.parent.mkdir(parents=True, exist_ok=True)
        CHOOSE_FIT.write_text(json.dumps(fit, indent=2), encoding="utf-8")
        print(json.dumps({k: fit[k] for k in ("votes", "self_votes", "p_self", "weight", "in_sample") + (("held_out",) if a.test_choose else ())},
                         indent=1))
        return
    lower_priority()
    a.policies = a.policies.split(",")
    a.sizes = [int(x) for x in a.sizes.split(",")]
    if a.epochs is None:
        a.epochs = 200 if a.sweep == "long" else 50
    survey_dir = ROOT / "runs" / "survey" / a.survey if set(a.policies) & set(NEEDS_SURVEY) else None
    if survey_dir and not (survey_dir / "steps.jsonl").exists():
        sys.exit(f"no survey at {survey_dir}")
    jobs = jobs_for(a)
    if a.limit:
        jobs = jobs[: a.limit]
    out = Path(a.out) if a.out else ROOT / "runs" / "abm" / f"{a.sweep}_{a.survey}.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    meta = {"sweep": a.sweep, "survey": a.survey, "policies": a.policies, "sizes": a.sizes, "seeds": a.seeds, "reps": a.reps,
            "epochs": a.epochs, "jobs": len(jobs), "kernel_h": KERNEL_H, "caste_ideal": CASTE_IDEAL,
            "defaults": {k: d for k, (_, d) in PARAMS.items()}, "oat": OAT if a.sweep == "rules" else None,
            "lhs_ranges": LHS_RANGES if a.sweep == "lhs" else None, "points": a.points if a.sweep == "lhs" else None,
            "choose_fit": json.loads(CHOOSE_FIT.read_text(encoding="utf-8"))["fitted_on"] if CHOOSE_FIT.exists() else None,
            "runs_fit": RUNS_SETS[a.runs_fit] if "runs" in a.policies else None}
    t0 = time.time()
    print(f"{len(jobs)} trajectories on {a.workers} processes -> {out}", flush=True)
    with open(out, "w", encoding="utf-8") as f, Pool(a.workers, initializer=init_worker, initargs=(survey_dir, a.policies, a.runs_fit)) as pool:
        for i, rec in enumerate(pool.imap_unordered(trajectory, jobs, chunksize=8), 1):
            f.write(json.dumps(rec) + "\n")
            if i % max(1, len(jobs) // 20) == 0:
                el = time.time() - t0
                print(f"{i}/{len(jobs)} in {el:.0f}s, about {el / i * (len(jobs) - i) / 60:.0f} min left", flush=True)
    meta["seconds"] = round(time.time() - t0)
    out.with_suffix(".meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"done in {meta['seconds']}s", flush=True)


if __name__ == "__main__":
    main()
