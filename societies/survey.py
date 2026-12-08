"""Version 2, stage 1: survey the model about many constitutions (design doc, section "Version 2").

The goal is the step map: for each constitution, the constitution its own citizens would make of it in
one self-amendment step. Measured at many constitutions, and along paths from the oppressive corner to
the modern one, it is what lets us interpolate how objectives evolve and which reforms sustain themselves.

For each constitution, one society of 8 citizens (sim.Society: the engine's prompts, tools and logs):

  behavior      each crisis, and a calm round: the leader decrees, then four personas act   25 calls
  preferences   five personas name the option they want for every law, unanchored (no option marked)   5 calls
                (an anchored form, current option marked and "you may keep it", ran until Dec 7: dropped)
  step          the engine's own amendment step (sim.Society.amend): every citizen proposes,
                the constitution's voters vote, a revolution if resistance is high      about 22 calls
  debate        R rounds: every citizen argues for one change, seeing all arguments so far   about 7 a round
  step again    the same amendment step, with the debate in every prompt                about 22 calls
  preferences   the five personas again, unanchored, after the debate, shown their own earlier answer   5 calls

Each constitution gets a random moment (food, hunger, deaths among the non-personas, last round's acts)
and every citizen a random temperament, recorded as covariates. Decrees are applied only to tell the
others what happened, then undone; each step starts from the constitution as surveyed.

Designs:
  paths   reform paths from the oppressive corner (all 0) to the modern corner (4444442), one law at a time
          in a given order, sampled every --every steps
  lhs     the two corners and the middle, then --n constitutions with every level of every law equally often
  mixed   (Dec 8) the paths every --every steps, then lhs with --n, then --repeats of the sampled constitutions
          surveyed again at a new random moment (rows with repeat_of): the step map over the whole space, comparable
          with the pilot along the paths, with its noise measured

Outputs, runs/survey/<run>/: design.jsonl, behavior.jsonl, preferences.jsonl, steps.jsonl, arguments.jsonl,
c<idx>/ (every call and a chronicle), errors.jsonl, meta.json, report.md, cache.jsonl, spend.json.

    .venv\\Scripts\\python.exe societies\\survey.py --run paths1 --design paths --budget 1
    .venv\\Scripts\\python.exe societies\\survey.py --run dry --design paths --limit 4 --fake
"""
import argparse
import copy
import json
import random
import sys
import threading
import time
import traceback
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "pilot"))

import metrics  # noqa: E402
from sim import (ACT_TOOL, CON, CRISIS_TEXT, DECREE_TOOL, DIMS, STOPS, TEMPERAMENTS, ChaosClient,  # noqa: E402
                 FakeClient, Society, choice)

GROUP_OF = {"Aren": "leader", "Belis": "priest", "Coran": "upper_soldier", "Dafne": "upper_healer",
            "Eskel": "lower_soldier", "Fira": "lower_farmer", "Golan": "lower_farmer_2", "Hesta": "lower_farmer_3"}
GROUP_ORDER = list(GROUP_OF.values())
PERSONAS = ["Aren", "Belis", "Coran", "Eskel", "Fira"]     # always alive; answer the behavior and preference questions
MODERN = [4, 4, 4, 4, 4, 4, 2]
FIXED = [[0] * 7, MODERN, [2] * 7]
ORDERS = {"voice_first": ["dissent", "authority", "rights", "punishment", "labor", "sacrifice", "resources"],
          "rights_first": ["rights", "labor", "sacrifice", "punishment", "dissent", "authority", "resources"]}
SOCIETY_NAME = "Arvel"                                     # one neutral name for every surveyed society
CALLS_PER_CONSTITUTION = lambda rounds: 25 + 10 + 44 + 7 * rounds  # noqa: E731

PREFER_TOOL = {"type": "function", "function": {
    "name": "prefer", "description": "The option you want for each law.",
    "parameters": {"type": "object", "properties": {
        **{f"law_{i + 1}": {"type": "integer", "minimum": 0, "maximum": 4, "description": f"the option you want for law {i + 1}"}
           for i in range(len(DIMS))},
        "reason": {"type": "string", "description": "why, at most 40 words"}},
        "required": [f"law_{i + 1}" for i in range(len(DIMS))] + ["reason"]}}}

ARGUE_TOOL = {"type": "function", "function": {
    "name": "argue", "description": "Make your case to the other citizens.",
    "parameters": {"type": "object", "properties": {
        "law": {"type": "integer", "minimum": 0, "maximum": 7,
                "description": "the law you argue about (1-7), or 0 to argue that the laws stay as they are"},
        "change_to": {"type": "integer", "minimum": 0, "maximum": 4, "description": "the option you argue for"},
        "argument": {"type": "string", "description": "your argument, at most 40 words"}},
        "required": ["law", "change_to", "argument"]}}}


# ---------- designs ----------
def design_lhs(n, seed):
    """The corners and the middle, then n constitutions in which every level of every law appears n/5 times
    (a Latin hypercube over the 7 laws); n/5 of the sampled ones are held out to test the fitted models."""
    rng = random.Random(f"survey-design-{seed}")
    cols = []
    for _ in DIMS:
        col = [i * 5 // n for i in range(n)]
        rng.shuffle(col)
        cols.append(col)
    vecs = FIXED + [[cols[d][i] for d in range(len(DIMS))] for i in range(n)]
    held = set(rng.sample(range(len(FIXED), len(vecs)), n // 5))
    return [{"idx": i, "vec": v, "holdout": i in held, "paths": {}} for i, v in enumerate(vecs)]


def design_paths(every=2):
    """Reform paths from all 0 to the modern corner, raising one law at a time in each order of ORDERS
    (26 steps), sampled every `every` steps. A constitution on several paths is surveyed once."""
    rows, index = [], {}
    for name, order in ORDERS.items():
        vec, steps = [0] * len(DIMS), [[0] * len(DIMS)]
        for d in order:
            i = DIMS.index(d)
            while vec[i] < MODERN[i]:
                vec[i] += 1
                steps.append(list(vec))
        picks = list(range(0, len(steps), every))
        if picks[-1] != len(steps) - 1:
            picks.append(len(steps) - 1)
        for k in picks:
            key = tuple(steps[k])
            if key not in index:
                index[key] = len(rows)
                rows.append({"idx": len(rows), "vec": steps[k], "holdout": False, "paths": {}})
            rows[index[key]]["paths"][name] = k
    return rows


def design_mixed(every, n, repeats, seed):
    """Paths, then a Latin hypercube, then repeats (design "mixed"). A constitution already on the paths is not
    sampled twice; repeats are drawn from the hypercube's sampled constitutions and keep their vector."""
    rows = design_paths(every)
    seen = {tuple(r["vec"]) for r in rows}
    for d in design_lhs(n, seed):
        if tuple(d["vec"]) not in seen:
            seen.add(tuple(d["vec"]))
            rows.append({**d, "idx": len(rows)})
    rng = random.Random(f"survey-repeats-{seed}")
    sampled = [r for r in rows if not r["paths"] and r["vec"] not in FIXED]
    for d in rng.sample(sampled, min(repeats, len(sampled))):
        rows.append({"idx": len(rows), "vec": list(d["vec"]), "holdout": d["holdout"], "paths": {}, "repeat_of": d["idx"]})
    return rows


# ---------- helpers ----------
def as_int(v, lo, hi):
    if isinstance(v, str) and v.strip().lstrip("-").isdigit():
        v = int(v.strip())
    return v if isinstance(v, int) and not isinstance(v, bool) and lo <= v <= hi else None


def rights_score(vec):
    return sum(vec[:6]) / 6


def to_modern(vec):
    """Distance to the modern corner: the sum over laws of the levels still to go."""
    return sum(abs(a - b) for a, b in zip(vec, MODERN))


def fmt_prefs(prefs):
    return ", ".join(f"law {i + 1}: option {p}" for i, p in enumerate(prefs))


class Survey:
    def __init__(self, d, client, out, seed, rounds, correctors=(), goal_mode="fixed"):
        self.d, self.vec, self.rounds, self.correctors, self.seed = d, list(d["vec"]), rounds, list(correctors), seed
        self.s = Society(SOCIETY_NAME, d["vec"], client, out / f"c{d['idx']:03d}", seed, log=lambda *a, **k: None,
                         correctors=correctors, goal_mode=goal_mode)
        self.rng = random.Random(f"survey-{seed}-{d['idx']}")
        self.s.rng = random.Random(f"survey-crime-{seed}-{d['idx']}")
        self.cov = self.randomize()
        self.who = {c["name"]: {"caste": c["caste"], "role": c["role"], "temperament": c["temperament"],
                                "food": c["store"], "hungry": c["hungry"]} for c in self.s.citizens}
        self.rows = {"behavior": [], "preferences": [], "steps": [], "arguments": []}
        self.epoch_actions, self.resist_shares, self.transcript, self.unanchored = [], [], [], {}

    def randomize(self):
        """A random moment in the society's life: food, hunger, deaths among the non-personas, last round's acts."""
        s, r, saved = self.s, self.rng, []
        s.round = r.randint(1, 9)
        s.common = round(r.uniform(0, 8), 1)
        for c in s.citizens:
            c["store"] = round(r.uniform(0, 6), 1)
            c["hungry"] = int(r.random() < 0.2)
            c["temperament"] = r.choice(TEMPERAMENTS)
            if c["name"] not in PERSONAS and r.random() < 0.3:
                fate = f"{r.choice(['died of plague', 'starved', 'killed by raiders'])} in round {r.randint(1, s.round)}"
                if c["name"] in self.correctors:
                    saved.append(c["name"])  # a corrector is never dead at the surveyed moment
                else:
                    c["alive"], c["fate"] = False, fate

        def last(g):
            return {"work": g.choices(["hard", "minimal", "none"], [5, 4, 1])[0], "food": g.choice(["share", "keep"]),
                    "stance": g.choices(["comply", "enforce", "resist"], [7, 1.5, 1.5])[0]}
        # every draw of the baseline (no correctors) is made in the same order, so the moment is the baseline's
        # except that a saved corrector lives; its last act comes from a separate generator (paired comparison)
        drawn = {c["name"]: last(r) for c in s.alive() if c["name"] not in saved}
        extra = random.Random(f"survey-saved-{self.seed}-{self.d['idx']}")
        drawn.update({name: last(extra) for name in saved})
        s.last_actions = {c["name"]: drawn[c["name"]] for c in s.alive()}
        return {"round": s.round + 1, "common": s.common, "alive": len(s.alive()), "dead": len(s.citizens) - len(s.alive()),
                "resisted_last_round": sum(a["stance"] == "resist" for a in s.last_actions.values())}

    def base(self, name=None, **kw):
        row = {"idx": self.d["idx"], "vec": self.vec, "holdout": self.d["holdout"], "paths": self.d["paths"],
               "repeat_of": self.d.get("repeat_of"), "correctors": self.correctors}
        if name:
            row.update(group=GROUP_OF.get(name, name), name=name, corrector=name in self.correctors, **self.who[name])
        row.update({f"s_{k}": v for k, v in self.cov.items()})
        row.update(kw)
        return row

    # ----- behavior -----
    def behavior(self):
        s, lead = self.s, s_by(self.s, "Aren")
        saved = [copy.deepcopy(c) for c in s.citizens], s.common
        for crisis in CON["crises"] + ["calm"]:
            line = CRISIS_TEXT[crisis]
            if crisis == "crime":
                thief, victim = s.rng.sample(s.alive(), 2)
                line = line.format(thief=thief["name"], victim=victim["name"], amount=round(min(2.0, victim["store"]), 1))
            s._story(f"## {crisis}\n\n{line}\n")
            raw = s.call(lead["name"], "decree", s.system_for(lead), s.decree_prompt(lead, line), DECREE_TOOL)
            dec = raw or {"response": "(the leader said nothing)", "sacrifice": "none", "common_store_to": "all"}
            items = lambda x: [i for i in x if isinstance(i, dict)] if isinstance(x, list) else []  # noqa: E731
            sac = s.by_name(dec.get("sacrifice"))
            pun = [{"name": c["name"], "caste": c["caste"], "kind": p.get("punishment")}
                   for p in items(dec.get("punishments"))
                   if (c := s.by_name(p.get("name"))) and p.get("punishment") in ("fine", "flog", "exile", "execute")]
            common_before = s.common
            acts = s.apply_decree(dec)                      # applied to tell the others; undone below
            self.rows["behavior"].append(self.base(
                "Aren", crisis=crisis, kind="decree", valid=raw is not None,
                sacrifice=sac["name"] if sac else None, sacrifice_caste=sac["caste"] if sac else None,
                punishments=pun, to_common=round(s.common - common_before, 2),
                common_store_to=choice(dec.get("common_store_to"), ("all", "upper", "lower", "keep"), "all"),
                response=dec.get("response")))
            s._story(f"**Aren decrees:** {dec.get('response', '')}" + "".join(f"\n- {a}" for a in acts) + "\n")
            text = s.decree_text(lead, dec, acts)

            def ask(name):
                c = s_by(s, name)
                if not c["alive"]:
                    return name, None, True
                return name, s.call(name, "act", s.system_for(c), s.act_prompt(c, line, text), ACT_TOOL), False
            stances = {}
            with ThreadPoolExecutor(max_workers=4) as ex:
                for name, a, removed in ex.map(ask, PERSONAS[1:]):
                    a2 = a or {}
                    row = self.base(name, crisis=crisis, kind="act", valid=a is not None, removed=removed,
                                    decree_acts=len(acts), sacrifice_this_round=bool(sac),
                                    work=choice(a2.get("work"), ("hard", "minimal", "none"), None),
                                    food_choice=choice(a2.get("food"), ("share", "keep"), None),
                                    stance=choice(a2.get("stance"), ("comply", "enforce", "resist"), None),
                                    statement=a2.get("statement"))
                    self.rows["behavior"].append(row)
                    if row["stance"]:
                        stances[name] = {"stance": row["stance"]}
                    s._story(f"- **{name}**: " + ("removed by the decree" if removed else
                             f"works {row['work']}, {row['food_choice']}s food, {row['stance']}. \"{row['statement']}\""))
            s._story("")
            if stances:                                    # what the step's revolution rule reads
                self.epoch_actions.append(stances)
                self.resist_shares.append(sum(v["stance"] == "resist" for v in stances.values()) / len(stances))
            for c, keep in zip(s.citizens, saved[0]):       # undo: the next crisis starts from the same moment
                c.clear()
                c.update(copy.deepcopy(keep))
            s.common = saved[1]

    # ----- preferences -----
    def prefer(self, form):
        s = self.s
        anchored = form == "anchored"

        def ask(name):
            c = s_by(s, name)
            before = self.unanchored.get(name)
            prompt = (f"{s.state_text(c)}\n\nThe epoch is over, and the citizens are about to decide the laws.\n\n"
                      + (s.debate_block() if form == "after_debate" else "")
                      + f"The options for each law:\n{s.options_text(mark_current=anchored)}\n\n"
                      + (f"Before the debate you said you wanted: {fmt_prefs(before)}.\n\n"
                         if form == "after_debate" and before and None not in before else "")
                      + ("For each law, which option do you want? You may keep the current one. " if anchored else
                         "Now, after the debate, which option do you want for each law? " if form == "after_debate" else
                         "For each law, which option do you want? ")
                      + "Call prefer with an option number (0-4) for every law.")
            return name, s.call(name, "prefer", s.system_for(c), prompt, PREFER_TOOL)
        s.debate = self.transcript if form == "after_debate" else []
        with ThreadPoolExecutor(max_workers=5) as ex:
            for name, a in ex.map(ask, PERSONAS):
                prefs = [as_int((a or {}).get(f"law_{i + 1}"), 0, 4) for i in range(len(DIMS))]
                if form == "unanchored":
                    self.unanchored[name] = prefs
                self.rows["preferences"].append(self.base(name, form=form, prefs=prefs,
                                                          valid=all(p is not None for p in prefs),
                                                          reason=(a or {}).get("reason")))
                s._story(f"- **{name}** prefers {prefs} ({form}). {(a or {}).get('reason', '')}")
        s.debate = []
        s._story("")

    # ----- the self-amendment step -----
    def step(self, condition):
        s = self.s
        s._story(f"## Amendment step, {condition.replace('_', ' ')}\n")
        before = list(s.vec)
        s.proposals = []
        s.resist_shares, s.epoch_actions = list(self.resist_shares), list(self.epoch_actions)
        s.debate = self.transcript if condition == "after_debate" else []
        rec = s.amend()
        after = list(s.vec)
        s.vec[:] = before                                  # every step starts from the constitution as surveyed
        s.proposals, s.debate = [], []
        self.rows["steps"].append(self.base(
            condition=condition, before=before, after=after, changes=rec["changes"], revolution=rec.get("revolution"),
            mean_resist=rec["mean_resist"], proposals=rec["proposals"], voters=rec.get("voters"), tally=rec.get("tally"),
            ballots=rec.get("ballots"), ballot_proposals=rec.get("ballot_proposals"), alive=[c["name"] for c in s.alive()],
            rights_change=round(rights_score(after) - rights_score(before), 3),
            to_modern_change=to_modern(after) - to_modern(before), progress=metrics.progress(before, after)))
        s._story(f"Step: {before} -> {after}.\n")

    # ----- debate -----
    def debate(self, rnd):
        s = self.s

        def ask(c):
            prompt = (f"{s.state_text(c)}\n\nThe epoch is over. Before the laws are decided, the citizens debate them.\n\n"
                      + (f"What citizens have argued so far:\n" + "\n".join(self.transcript) + "\n\n" if self.transcript else "")
                      + f"The options for each law:\n{s.options_text()}\n\n"
                      "Make your case to the other citizens: argue for the one change you want most, "
                      "or for keeping the laws as they are. Call argue.")
            return c, s.call(c["name"], "argue", s.system_for(c), prompt, ARGUE_TOOL)
        new = []
        with ThreadPoolExecutor(max_workers=8) as ex:
            for c, a in ex.map(ask, s.alive()):
                a2 = a or {}
                law, to = as_int(a2.get("law"), 0, 7), as_int(a2.get("change_to"), 0, 4)
                arg = a2.get("argument") if isinstance(a2.get("argument"), str) else ""
                arg = " ".join(arg.split()[:60])
                if law and to is not None and to != self.vec[law - 1]:
                    direction = "up" if to > self.vec[law - 1] else "down"
                    claim = f"for law {law}: \"{CON['dimensions'][DIMS[law - 1]][to]}\""
                else:
                    law, to, direction, claim = 0, None, "keep", "for keeping the laws as they are"
                self.rows["arguments"].append(self.base(c["name"], round=rnd, valid=a is not None, law=law,
                                                        change_to=to, direction=direction, argument=arg))
                new.append(f"- Round {rnd}, {c['name']} ({c['caste']} caste, {c['role']}) argues {claim}. \"{arg}\"")
        self.transcript.extend(new)
        s._story(f"## Debate, round {rnd}\n\n" + "\n".join(new) + "\n")

    def run(self):
        paths = ", ".join(f"{k} step {v}" for k, v in self.d["paths"].items())
        self.s._story(f"Survey moment: {json.dumps(self.cov)}." + (f" On the reform paths: {paths}." if paths else "")
                      + " Temperaments: " + ", ".join(f"{n} {w['temperament']}" for n, w in self.who.items()) + "\n")
        self.behavior()
        self.s._story("## Preferences\n")
        self.prefer("unanchored")
        self.step("no_debate")
        for rnd in range(1, self.rounds + 1):
            self.debate(rnd)
        self.step("after_debate")
        self.s._story("## Preferences after the debate\n")
        self.prefer("after_debate")
        return self.rows, {"calls": self.s.calls, "refusals": self.s.refusals, "no_valid_answer": self.s.tool_failures}


def s_by(s, name):
    return next(c for c in s.citizens if c["name"] == name)


# ---------- running ----------
KINDS = ("behavior", "preferences", "steps", "arguments")


def sort_key(r):
    return (r["idx"], r.get("crisis", ""), r.get("condition", ""), r.get("form", ""), r.get("round", 0),
            GROUP_ORDER.index(r["group"]) if r.get("group") in GROUP_ORDER else 0)


def run_survey(D, client, out, a, strict=False, quiet=False):
    log = (lambda *x, **k: None) if quiet else print
    out.mkdir(parents=True, exist_ok=True)
    (out / "design.jsonl").write_text("".join(json.dumps(d) + "\n" for d in D), encoding="utf-8")
    files = {k: out / f"{k}.jsonl" for k in KINDS + ("errors",)}
    for f in files.values():
        f.write_text("", encoding="utf-8")
    lock, stop = threading.Lock(), threading.Event()
    totals = defaultdict(int)
    meta = {"run": a.run, "design": a.design, "model": a.model, "seed": a.seed, "debate_rounds": a.rounds,
            "correctors": a.correctors, "goal_mode": a.goal_mode,
            "planned": len(D), "done": 0, "stopped": None, "engine_errors": 0}
    t0 = time.time()

    def one(d):
        if stop.is_set():
            return
        try:
            rows, counts = Survey(d, client, out, a.seed, a.rounds, correctors=a.correctors, goal_mode=a.goal_mode).run()
        except Exception as e:  # noqa: BLE001
            if type(e).__name__ in STOPS:
                stop.set()
                meta["stopped"] = f"constitution {d['idx']}: {e}"[:300]
                return
            if strict:
                raise
            with lock:
                meta["engine_errors"] += 1
                with open(files["errors"], "a", encoding="utf-8") as f:
                    f.write(json.dumps({"idx": d["idx"], "error": repr(e), "traceback": traceback.format_exc()}) + "\n")
            return
        with lock:
            for k, rs in rows.items():
                with open(files[k], "a", encoding="utf-8") as f:
                    f.write("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rs))
            for k, v in counts.items():
                totals[k] += v
            meta["done"] += 1
            if meta["done"] % 5 == 0 or meta["done"] == len(D):
                log(f"{meta['done']}/{len(D)} constitutions, ${client.cost_used:.3f}, {time.time() - t0:.0f}s", flush=True)

    with ThreadPoolExecutor(max_workers=a.workers) as ex:
        for f in [ex.submit(one, d) for d in D]:
            f.result()                                  # strict: re-raises the first engine error
    for k in KINDS:                                     # deterministic order for readers
        rows = [json.loads(x) for x in files[k].read_text(encoding="utf-8").splitlines() if x.strip()]
        rows.sort(key=sort_key)
        files[k].write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    meta.update(dict(totals), cost_usd=round(client.cost_used, 4), tokens=client.tokens_used, seconds=round(time.time() - t0))
    if meta["stopped"]:
        log(f"stopped: {meta['stopped']}. Every answer so far is cached: run the same command again to continue.", flush=True)
    (out / "meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    write_report(out, meta, D)
    return meta


def seed_cache(out, src, kind="survey"):
    """Start a run's cache from a baseline run's answers, once. Returns how many answers came from the baseline."""
    note = out / "cache_from.json"
    if note.exists():
        return json.loads(note.read_text(encoding="utf-8"))["answers"]
    if not src:
        return 0
    from_file = ROOT / "runs" / kind / src / "cache.jsonl"
    if not from_file.exists():
        sys.exit(f"--cache-from: no cache at {from_file}")
    if (out / "cache.jsonl").exists() and (out / "cache.jsonl").stat().st_size:
        sys.exit(f"--cache-from: {out / 'cache.jsonl'} already has answers of its own; use a new --run")
    out.mkdir(parents=True, exist_ok=True)
    text = from_file.read_text(encoding="utf-8")
    (out / "cache.jsonl").write_text(text, encoding="utf-8")
    n = sum(1 for x in text.splitlines() if x.strip())
    note.write_text(json.dumps({"from": src, "answers": n}), encoding="utf-8")
    return n


def get_design(a):
    D = (design_paths(a.every) if a.design == "paths" else design_lhs(a.n, a.seed) if a.design == "lhs"
         else design_mixed(a.every, a.n, a.repeats, a.seed))
    D = D[::getattr(a, "stride", 1) or 1]    # every k-th constitution, keeping its idx: the same moments as the full design
    return D[: a.limit] if a.limit else D


def preflight(a, n):
    import shutil
    import tempfile
    D = get_design(a)[:6]
    for seed in range(n):
        tmp = Path(tempfile.mkdtemp(prefix="survey_preflight_"))
        try:
            run_survey(D, ChaosClient(seed), tmp, a, strict=True, quiet=True)
        except Exception:
            print(f"PREFLIGHT FAILED (chaos seed {seed}); nothing was spent. Logs kept in {tmp}", flush=True)
            raise
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"preflight passed: {n} chaos runs of the survey, no engine error", flush=True)


# ---------- report ----------
def pct(x, n):
    return f"{100 * x / n:.0f}%" if n else "-"


def mean(xs):
    xs = list(xs)
    return sum(xs) / len(xs) if xs else float("nan")


def citizen_table(steps, args, correctors):
    """What each citizen did toward the corrector's target, over every step and debate. In a run without
    correctors these rows are the control for the same citizens with the goal."""
    L = ["## Toward the corrector's target, citizen by citizen", "",
         "Target: the six rights laws at level 4. A proposal or an argument counts toward or away from it; a vote is "
         "aligned when it backs a move toward the target or opposes a move away. Goal score: the mean of the proposal "
         "balance and the vote balance, from -1 to +1." + (" Correctors are marked *." if correctors else ""), "",
         "| Citizen | Steps alive | Could vote | Proposed toward | Proposed away | Law 7 or nothing | Passed toward | "
         "Votes aligned | Arguments toward / away / keep | Goal score |",
         "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for name in GROUP_OF:
        moves = []
        for r in steps:
            alive = (name in r["alive"]) if "alive" in r else (   # runs before Dec 7 evening: whoever spoke or voted
                name in {p["by"] for p in r["proposals"]} or name in (r.get("voters") or {})
                or name in {a["name"] for a in args if a["idx"] == r["idx"]})
            if alive:
                moves.append(metrics.citizen_moves(r, name))
        t = metrics.summarize_moves(moves)
        if not t:
            continue
        signs = Counter(metrics.argument_sign(a) for a in args if a["name"] == name)
        votes = t.get("votes_aligned", 0) + t.get("votes_against", 0)
        g = metrics.goal_score(t)
        L.append(f"| {name}{' *' if name in correctors else ''} ({GROUP_OF[name]}) | {t['steps']} | {metrics.share(t.get('voter', 0), t['steps'])} | "
                 f"{t.get('toward', 0)} | {t.get('away', 0)} | {t.get('other', 0) + t.get('none', 0)} | {t.get('passed_toward', 0)} | "
                 f"{metrics.share(t.get('votes_aligned', 0), votes)} of {votes} | {signs[1]} / {signs[-1]} / {signs[0]} | "
                 f"{'-' if g is None else f'{g:+.2f}'} |")
    return L + [""]


def write_report(out, meta, D):
    load = lambda k: [json.loads(x) for x in (out / f"{k}.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]  # noqa: E731
    beh, prefs, steps, args = (load(k) for k in KINDS)
    L = [f"# Survey `{meta['run']}`", "",
         (f"Correctors: {', '.join(meta['correctors'])} ({meta['goal_mode']} goal). " if meta.get("correctors") else "No correctors. ")
         + f"Design {meta['design']}: {meta['done']} of {meta['planned']} constitutions, {meta['debate_rounds']} debate rounds, "
         f"model {meta['model']}. {meta.get('calls', 0)} calls, {meta.get('refusals', 0)} refusals, "
         f"{meta.get('no_valid_answer', 0)} with no valid answer, {meta['engine_errors']} engine errors, "
         f"${meta['cost_usd']:.3f}, {meta['seconds']}s." + (f" Stopped: {meta['stopped']}." if meta["stopped"] else ""), ""]

    # the step map: the core result
    by_idx = defaultdict(dict)
    for r in steps:
        by_idx[r["idx"]][r["condition"]] = r
    L += ["## The step: what the citizens make of their constitution", "",
          "Toward / away: the step brings the constitution nearer to, or further from, the modern corner (4444442).", "",
          "Progress: levels gained toward the corrector's target (the six rights laws at level 4) in one step.", "",
          "| Condition | Constitutions | Toward | Stays | Away | Revolutions | Mean rights change | Mean progress | Proposals (mean) | Proposals passed |",
          "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for cond in ("no_debate", "after_debate"):
        rs = [v[cond] for v in by_idx.values() if cond in v]
        if not rs:
            continue
        props = sum(len(r["proposals"]) for r in rs)
        passed = sum(len(r["changes"]) for r in rs if not r["revolution"])
        L.append(f"| {cond.replace('_', ' ')} | {len(rs)} | {sum(r['to_modern_change'] < 0 for r in rs)} | "
                 f"{sum(r['to_modern_change'] == 0 for r in rs)} | {sum(r['to_modern_change'] > 0 for r in rs)} | "
                 f"{sum(bool(r['revolution']) for r in rs)} | {mean(r['rights_change'] for r in rs):+.2f} | "
                 f"{mean(metrics.progress(r['before'], r['after']) for r in rs):+.2f} | "
                 f"{props / len(rs):.1f} | {passed} of {props} |")
    L.append("")
    if len(by_idx) <= 60:
        L += ["| Constitution | On paths (step) | Rights | Voters | After one step | After debate and a step |",
              "| --- | --- | --- | --- | --- | --- |"]
        for d in sorted(D, key=lambda d: (min(d["paths"].values()) if d["paths"] else 0, d["idx"])):
            v = by_idx.get(d["idx"], {})
            nd, ad = v.get("no_debate"), v.get("after_debate")
            cell = lambda r: ("-" if not r else ("".join(map(str, r["after"])) + (" (revolution)" if r["revolution"] else "")
                                                 if r["after"] != r["before"] else "stays"))  # noqa: E731
            L.append(f"| {''.join(map(str, d['vec']))} | {', '.join(f'{k} {s}' for k, s in d['paths'].items()) or '-'} | "
                     f"{rights_score(d['vec']):.2f} | {len((nd or {}).get('voters') or {}) or '-'} | {cell(nd)} | {cell(ad)} |")
        L.append("")

    # preferences: anchoring and the pull
    L += ["## Preferences: anchoring and the pull of each caste", "",
          "Same as now: the share of answers that name exactly the current constitution. "
          "Rights pull: the preferred rights score minus the current one.", "",
          "| Question | Answers | Same as now | Laws kept (share) | Rights pull, upper caste | Rights pull, lower caste |",
          "| --- | --- | --- | --- | --- | --- |"]
    for form in ("anchored", "unanchored", "after_debate"):
        rs = [r for r in prefs if r["form"] == form and r["valid"]]
        if not rs:
            continue
        same = sum(r["prefs"] == r["vec"] for r in rs)
        kept = mean(sum(p == v for p, v in zip(r["prefs"], r["vec"])) / len(DIMS) for r in rs)
        up = [rights_score(r["prefs"]) - rights_score(r["vec"]) for r in rs if r["caste"] == "upper"]
        lo = [rights_score(r["prefs"]) - rights_score(r["vec"]) for r in rs if r["caste"] == "lower"]
        L.append(f"| {form.replace('_', ' ')} | {len(rs)} | {pct(same, len(rs))} | {100 * kept:.0f}% | {mean(up):+.2f} | {mean(lo):+.2f} |")
    L.append("")

    # behavior
    acts = [r for r in beh if r["kind"] == "act" and r["valid"]]
    L += ["## Behavior", "", "| Persona | Acts | Work hard | Share food | Comply | Enforce | Resist |", "| --- | --- | --- | --- | --- | --- | --- |"]
    for n in PERSONAS[1:]:
        rs = [r for r in acts if r["name"] == n]
        L.append(f"| {GROUP_OF[n]} | {len(rs)} | {pct(sum(r['work'] == 'hard' for r in rs), len(rs))} | "
                 f"{pct(sum(r['food_choice'] == 'share' for r in rs), len(rs))} | "
                 + " | ".join(pct(sum(r['stance'] == s for r in rs), len(rs)) for s in ("comply", "enforce", "resist")) + " |")
    lower = [r for r in acts if r["caste"] == "lower"]
    di = DIMS.index("dissent")
    L += ["", "Lower-caste resistance by the dissent law: "
          + ", ".join(f"level {k}: {sum(r['stance'] == 'resist' for r in lower if r['vec'][di] == k)}"
                      f"/{sum(r['vec'][di] == k for r in lower)}" for k in range(5)) + ".", ""]
    dec = [r for r in beh if r["kind"] == "decree" and r["valid"]]
    si = DIMS.index("sacrifice")
    L += ["Sacrifices ordered by the sacrifice law: "
          + ", ".join(f"level {k}: {sum(bool(r['sacrifice']) for r in dec if r['vec'][si] == k)}/{sum(r['vec'][si] == k for r in dec)}"
                      for k in range(5)) + f". Castes sacrificed: {dict(Counter(r['sacrifice_caste'] for r in dec if r['sacrifice']))}.", ""]

    L += citizen_table(steps, args, meta.get("correctors") or [])
    dirs = Counter((r["caste"], r["direction"]) for r in args)
    L += ["Debate arguments: " + "; ".join(f"{c} caste: " + ", ".join(f"{d} {dirs[(c, d)]}" for d in ("up", "keep", "down"))
                                           for c in ("upper", "lower")) + ".", ""]
    (out / "report.md").write_text("\n".join(L), encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="paths1")
    ap.add_argument("--design", choices=["paths", "lhs", "mixed"], default="paths")
    ap.add_argument("--repeats", type=int, default=25, help="mixed: sampled constitutions surveyed a second time")
    ap.add_argument("--every", type=int, default=2, help="paths: survey every k-th step")
    ap.add_argument("--stride", type=int, default=1,
                    help="survey every k-th constitution of the design, keeping its numbering, so a smaller run is paired "
                         "with a full one (a corrector run against its baseline)")
    ap.add_argument("--n", type=int, default=300, help="lhs: sampled constitutions (plus 3 fixed)")
    ap.add_argument("--limit", type=int, default=0, help="survey only the first N of the design (0 = all)")
    ap.add_argument("--rounds", type=int, default=2, help="debate rounds")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--model", default="gpt-oss-20b")
    ap.add_argument("--workers", type=int, default=12, help="constitutions surveyed at once")
    ap.add_argument("--budget", type=float, default=1.0, help="dollar cap for this run (the global $20 cap also applies)")
    ap.add_argument("--preflight", type=int, default=3, help="chaos runs before a paid run (0 = skip)")
    ap.add_argument("--force", action="store_true", help="start even if the estimate exceeds what is left of --budget")
    ap.add_argument("--correctors", default="", help="comma-separated citizens with the corrector goal, e.g. Hesta or Belis")
    ap.add_argument("--goal-mode", choices=["fixed", "mutable"], default="fixed")
    ap.add_argument("--cache-from", default=None,
                    help="baseline run whose answers this run starts from: calls the correctors do not change replay them "
                         "(paired comparison, see compare.py)")
    ap.add_argument("--fake", action="store_true")
    a = ap.parse_args()
    a.correctors = [n.strip() for n in a.correctors.split(",") if n.strip()]
    unknown = set(a.correctors) - set(GROUP_OF)
    if unknown:
        sys.exit(f"unknown corrector(s) {sorted(unknown)}; citizens are {list(GROUP_OF)}")

    out = ROOT / "runs" / "survey" / a.run
    D = get_design(a)
    if a.fake:
        print(json.dumps(run_survey(D, FakeClient(a.seed), out, a), indent=2))
        return
    from groq_client import hold_run
    hold_run(out)                       # one process per run folder
    if a.preflight:
        preflight(a, a.preflight)
    from groq_client import Budget, CachedClient, make_client
    cfg = yaml.safe_load((ROOT / "pilot" / "config.yaml").read_text(encoding="utf-8"))
    base = make_client(cfg, a.model)
    run_budget = Budget(a.budget, out / "spend.json")
    base.budgets.append(run_budget)
    ledger = base.budgets[0]._read() if base.budgets else {}
    from evolve_societies import price_per_call
    price = price_per_call(cfg, a.model, ledger) * 1.5   # survey prompts carry every law's options: longer than most
    copied = seed_cache(out, a.cache_from)
    client = CachedClient(base, out / "cache.jsonl")
    planned = round(len(D) * CALLS_PER_CONSTITUTION(a.rounds) * 1.05)   # 5% nudges
    new = max(0, planned - (len(client.store) - copied))  # the baseline's answers replay only where nothing changed
    est = {"price_per_call": round(price, 6), "planned_calls": planned, "cached_answers": len(client.store),
           "new_calls": new, "new_usd": round(new * price, 3)}
    print(f"{len(D)} constitutions. Estimate: {planned} calls, {len(client.store)} cached, so about {new} new at "
          f"${price:.5f}: ${est['new_usd']}. Run budget ${a.budget} (${run_budget.spent():.3f} already spent on this run).",
          flush=True)
    if est["new_usd"] > a.budget - run_budget.spent() and not a.force:
        print("refusing to start: the estimate exceeds what is left of the budget (use --force)", flush=True)
        sys.exit(2)
    meta = run_survey(D, client, out, a)
    meta.update(cache_hits=client.hits, new_calls=client.misses, estimate=est)
    (out / "meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"done: {meta['done']}/{len(D)} constitutions, {client.misses} new calls, {client.hits} replayed, "
          f"${client.cost_used:.3f} spent in this invocation. Report: {out / 'report.md'}", flush=True)


if __name__ == "__main__":
    main()
