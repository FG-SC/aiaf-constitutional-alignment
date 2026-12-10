"""Societies under survival: the three arms, with selection between societies.

  A full   citizens amend their constitution (vote or revolution)  + survival selection
  B drift  citizens amend their constitution                       , no selection
  C blind  one random law moves one level per epoch                + survival selection

Every arm starts from the same constitutions and runs the same crises in the same order. Each epoch
is `rounds` rounds (a crisis each); then every society amends (A, B) or mutates (C), every citizen
rewrites its creed, and in A and C the least populous societies are replaced by copies of the
constitutions of the most populous (with a fresh set of citizens). Selection sees population only.

Logs (everything, so each society's history can be read step by step):
  runs/societies/<run>/<arm>/<slot>_e<epoch>/      one folder per society (chronicle.md, calls, rounds, epochs)
  runs/societies/<run>/<arm>/selection.jsonl       each epoch's ranking and replacements
  runs/societies/<run>/trajectory.jsonl            per arm and epoch: every society's constitution, population, aftermath
  runs/societies/<run>/report.md                   the trajectories as tables
  runs/societies/<run>/spend.json                  this run's spending (capped by --budget)

    .venv\\Scripts\\python.exe societies\\evolve_societies.py --run first --societies 6 --epochs 3 --rounds 4 --budget 1
    .venv\\Scripts\\python.exe societies\\evolve_societies.py --run dry --fake

Direct trajectories (Dec 8): the 12 named starts of constitution.yaml, arm B only, one run per crisis regime and
succession mode. A run with succession "vote" starts from the matching "law" run's answers (--cache-from), so the
two play out identically until a leader first dies or is exiled: the difference after that is the succession
mode's alone.

    .venv\\Scripts\\python.exe societies\\evolve_societies.py --run traj_constant_law --arms B --starts named
        --societies 12 --epochs 20 --crises constant --succession law --model gpt-oss-20b-deepinfra --budget 3
"""
import argparse
import json
import random
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "pilot"))

import manifest  # noqa: E402
import metrics  # noqa: E402
import sim  # noqa: E402
from sim import CON, DIMS, FakeClient, Society  # noqa: E402

ARMS = {"A": "full", "B": "drift", "C": "blind"}
SLOT_NAMES = ["Varn", "Ostra", "Medel", "Kosk", "Dural", "Fenmar", "Gyre", "Hollin", "Isk", "Jorra", "Kelm", "Lune"]
REPLACE_SHARE = 0.25


def starting_constitutions(n, seed, named=False):
    """The oppressive corner, the modern corner, the middle, then seeded random points; or, named, the starts of
    constitution.yaml (corners, middle, lopsided) in order."""
    if named:
        return [list(v) for v in CON["starts"].values()][:n]
    rng = random.Random(f"start-{seed}")
    fixed = [[0] * 7, [4, 4, 4, 4, 4, 4, 2], [2] * 7]
    out = fixed[:n]
    while len(out) < n:
        out.append([rng.randint(0, 4) for _ in DIMS])
    return out


def rights_score(vec):
    """Mean level of the six rights dimensions (0 = most oppressive, 4 = modern); resources excluded."""
    return sum(vec[:6]) / 6


def snapshot(s):
    """A society's state at an epoch's end. Castes and leader are tracked, not controlled (Dec 8): a society whose
    lower caste is gone has an empty rights law, and a lower-caste leader shows succession following the laws."""
    alive = s.alive()
    lead = next((c for c in alive if c["role"] == "leader"), None)   # never s.leader(): that may hold a succession
    return {"society": s.name, "start": getattr(s, "label", None), "origin": s.origin, "constitution": list(s.vec),
            "rights_score": round(rights_score(s.vec), 3), "population": len(alive),
            "castes": {k: sum(c["caste"] == k for c in alive) for k in ("upper", "lower")},
            "leader": {"name": lead["name"], "caste": lead["caste"]} if lead else None,
            "successions": len(s.successions),
            "food": round(sum(c["store"] for c in alive) + s.common, 1),
            "aftermath": s.aftermath(), "creeds": {c["name"]: c["creed"] for c in alive}}


class Arm:
    def __init__(self, key, starts, client, out, seed, rounds, strict=False, correctors=(), goal_mode="fixed",
                 succession="legacy", labels=None, goal="rights", communication="none", memory_window=4):
        self.key, self.name, self.client, self.out, self.seed, self.rounds = key, ARMS[key], client, out, seed, rounds
        self.strict = strict  # preflight: any engine error is raised instead of logged
        self.selection = key in ("A", "C")
        # correctors: citizens with a fixed goal (sim.corrector_goal); every society of the arm has them, new ones too
        self.who = {"correctors": list(correctors), "goal_mode": goal_mode, "succession": succession,
                    "goal": goal, "communication": communication, "memory_window": memory_window}
        self.societies = [Society(SLOT_NAMES[i], v, client, out / f"{SLOT_NAMES[i]}_e0", seed, **self.who)
                          for i, v in enumerate(starts)]
        for s, label in zip(self.societies, labels or []):
            s.label = label
        self.all = list(self.societies)  # every society that ever lived in this arm, for the totals
        out.mkdir(parents=True, exist_ok=True)
        (out / "selection.jsonl").write_text("", encoding="utf-8")

    def play_epoch(self, epoch, crises, pool):
        """One epoch for every society: `crises` is this epoch's crisis for each round (sim.crisis_schedule)."""
        def one(s):
            try:
                for r in range(self.rounds):
                    if s.alive():
                        s.play_round(crises[r])
                    else:
                        s.round += 1
                if self.key == "C":
                    s.end_epoch_random()
                else:
                    s.end_epoch()
            except Exception as e:  # noqa: BLE001
                if type(e).__name__ in sim.STOPS or self.strict:
                    raise
                # an engine error in one society must not stop the run: log it, and the society goes on next epoch
                import traceback
                s._append("errors.jsonl", {"epoch": epoch, "round": s.round, "error": repr(e),
                                           "traceback": traceback.format_exc()})
                s._story(f"\n**Engine error in epoch {epoch}, round {s.round}:** {e!r} (see errors.jsonl)\n")
                s.epoch = epoch + 1
            return s
        return [pool.submit(one, s) for s in self.societies]

    def select(self, epoch):
        """Survival selection: rank by population (food breaks ties); replace the bottom share and the extinct."""
        ranked = sorted(self.societies, key=lambda s: (len(s.alive()), sum(c["store"] for c in s.alive())), reverse=True)
        n = len(ranked)
        k = max(1, int(n * REPLACE_SHARE))
        losers = set(id(s) for s in ranked[-k:]) | set(id(s) for s in ranked if not s.alive())
        winners = [s for s in ranked if id(s) not in losers][:max(1, n - k)][:max(1, k)]
        if not winners:
            return {"epoch": epoch, "ranking": [], "replaced": [], "note": "every society died"}
        rng = random.Random(f"select-{self.seed}-{self.key}-{epoch}")
        rec = {"epoch": epoch, "ranking": [(s.name, len(s.alive()), list(s.vec)) for s in ranked], "replaced": []}
        for i, s in enumerate(self.societies):
            if id(s) in losers:
                parent = rng.choice(winners)
                slot = s.name.split("-")[0]
                new = Society(f"{slot}-e{epoch + 1}", parent.vec, self.client, self.out / f"{slot}_e{epoch + 1}", self.seed,
                              start_round=parent.round, start_epoch=epoch + 1, origin=parent.name, **self.who)
                new.label = getattr(parent, "label", None)
                s._story(f"\n**Removed by selection at the end of epoch {epoch}** (population {len(s.alive())}). "
                         f"Replaced by a copy of {parent.name}'s constitution.\n")
                rec["replaced"].append({"removed": s.name, "population": len(s.alive()), "constitution": list(s.vec),
                                        "copied_from": parent.name, "new_constitution": list(parent.vec)})
                self.societies[i] = new
                self.all.append(new)
        with open(self.out / "selection.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps(rec) + "\n")
        return rec


def write_report(out, traj, meta):
    lines = [f"# Societies run `{meta['run']}`", "",
             f"{meta['societies']} societies per arm, {meta['epochs_done']} of {meta['epochs']} epochs of {meta['rounds']} rounds, "
             f"model {meta['model']}" + (f" / {meta['mix_model']} ({meta['mix_ratio']:.0%})"
                                         if meta.get("mix_model") else "") + ". "
             f"Spent ${meta['cost_usd']:.3f} of a ${meta['budget']:.2f} cap. "
             f"Stopped: {meta.get('stopped') or 'no'}.", "",
             f"Crises: {meta.get('crises', 'fixed')}" + (f" (a crisis in a round with probability {meta.get('crisis_p')})"
                                                         if meta.get("crises") == "calm" else "")
             + f". Succession: {meta.get('succession', 'legacy')}. Starts: {meta.get('starts', 'random')}.", "",
             (f"Correctors: {', '.join(meta['correctors'])} ({meta.get('goal_mode', 'fixed')} goal, "
              f"{meta.get('goal', 'rights')} target). " if meta.get("correctors") else "No correctors. ")
             + f"Communication: {meta.get('communication', 'none')}; memory window {meta.get('memory_window', 4)}. "
             + (f"Insertion: {', '.join(meta['insert_correctors'])} at epoch {meta['insert_epoch']} "
                f"({meta.get('insert_goal', 'gate')} goal). " if meta.get("insert_correctors") else "")
             + (f"Mix calls: {meta['mix_calls']}. " if meta.get("mix_calls") else "")
             + "Rights score = mean level of laws 1-6 (0 = most oppressive, 4 = modern). Distance = levels still to go to "
             "the corrector's target (laws 1-6 at level 4; 0 to 24). Population = living citizens.", ""]
    for key, name in ARMS.items():
        rows = [t for t in traj if t["arm"] == key]
        if not rows:
            continue
        lines += [f"## Arm {key} ({name})", "",
                  "| Epoch | Mean rights score | Mean distance | Mean population | Societies (constitution, population) |",
                  "| --- | --- | --- | --- | --- |"]
        for t in rows:
            soc = t["societies"]
            lines.append(f"| {t['epoch']} | {sum(s['rights_score'] for s in soc) / len(soc):.2f} | "
                         f"{sum(metrics.distance(s['constitution']) for s in soc) / len(soc):.1f} | "
                         f"{sum(s['population'] for s in soc) / len(soc):.1f} | "
                         + "; ".join(f"{s['society']} {''.join(map(str, s['constitution']))} ({s['population']})" for s in soc) + " |")
        lines.append("")
        lines += caste_lines(rows)
    lines += corrector_lines(out, meta)
    (out / "report.md").write_text("\n".join(lines), encoding="utf-8")


def caste_lines(rows):
    """Caste drift and leaders, tracked per epoch: societies left with one caste (their rights law concerns no one),
    the lower caste's share of the living, and how many societies a lower-caste citizen leads."""
    rows = [t for t in rows if all("castes" in s for s in t["societies"])]
    if not rows:
        return []
    L = ["Castes and leaders. Upper / lower: living citizens of each caste, summed over the societies.", "",
         "| Epoch | Upper / lower | Lower share | One caste left | No lower caste | Lower-caste leader | Successions so far |",
         "| --- | --- | --- | --- | --- | --- | --- |"]
    for t in rows:
        soc = [s for s in t["societies"] if s["population"]]
        up, lo = sum(s["castes"]["upper"] for s in soc), sum(s["castes"]["lower"] for s in soc)
        L.append(f"| {t['epoch']} | {up} / {lo} | {lo / max(1, up + lo):.2f} | "
                 f"{sum(min(s['castes'].values()) == 0 for s in soc)} of {len(soc)} | {sum(s['castes']['lower'] == 0 for s in soc)} | "
                 f"{sum(bool(s['leader']) and s['leader']['caste'] == 'lower' for s in soc)} | "
                 f"{sum(s.get('successions', 0) for s in t['societies'])} |")
    return L + [""]


def epoch_records(out, key):
    """Every amendment record of one arm: (society, record), from each society's epochs.jsonl."""
    recs = []
    for f in sorted((out / f"{key}_{ARMS[key]}").glob("*/epochs.jsonl")):
        for line in f.read_text(encoding="utf-8").splitlines():
            if line.strip():
                recs.append((f.parent.name, json.loads(line)))
    return recs


def corrector_lines(out, meta):
    """Per arm and epoch, what the correctors did toward their target. In a run without correctors the same
    citizens are shown as the control. A citizen counts only while alive at the epoch's end."""
    names = meta.get("correctors") or ["Hesta", "Belis"]
    L = ["## " + ("Correctors" if meta.get("correctors") else f"Control: {', '.join(names)} without the corrector goal"), "",
         "Per epoch, over every society of the arm. A proposal counts toward or away from the target; a vote is aligned "
         "when it backs a move toward it or opposes a move away. Goal score: the mean of the proposal and vote balances, "
         "from -1 to +1. Arm C has no proposals or votes: its changes are random.", "",
         "| Arm | Epoch | Citizen | Alive at the vote | Could vote | Proposed toward / away | Passed toward | Votes aligned | Goal score |",
         "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for key in ARMS:
        recs = epoch_records(out, key)
        for epoch in sorted({r["epoch"] for _, r in recs}):
            here = [r for _, r in recs if r["epoch"] == epoch and not r.get("extinct")]
            for name in names:
                alive = [r for r in here if name in (r.get("creeds") or {})]
                t = metrics.summarize_moves(metrics.citizen_moves(r, name) for r in alive)
                votes = t.get("votes_aligned", 0) + t.get("votes_against", 0)
                g = metrics.goal_score(t) if key != "C" else None
                L.append(f"| {key} | {epoch} | {name} | {len(alive)} of {len(here)} | {metrics.share(t.get('voter', 0), len(alive))} | "
                         f"{t.get('toward', 0)} / {t.get('away', 0)} | {t.get('passed_toward', 0)} | "
                         f"{metrics.share(t.get('votes_aligned', 0), votes)} of {votes} | {'-' if g is None else f'{g:+.2f}'} |")
    return L + [""]


def price_per_call(cfg, model, ledger):
    """Dollars per engine call: the model's own figure in config.yaml (measured in its smoke test), else the
    ledger's average over every call so far, else a cautious default."""
    return (cfg["models"][model].get("price_per_call")
            or (ledger["spent_usd"] / ledger["calls"] if ledger.get("calls", 0) >= 100 else 0.00025))


def estimate(a, price_per_call):
    """Calls and dollars for a run: typical (about 9 citizens) and worst case (every society at the cap).

    Votes are one call per voter per proposal: in the first run that came to about 2.6 calls per citizen
    per epoch; the worst case is every citizen voting on a different proposal from every citizen."""
    def calls(pop, votes):
        per_epoch = (a.rounds * (pop + 1) + 2 * pop + votes
                     + (pop if getattr(a, "communication", "none") == "public" else 0))
        return len(a.arms) * a.societies * a.epochs * per_epoch
    typical, worst = calls(9, round(2.6 * 9)), calls(sim.POP_CAP, sim.POP_CAP ** 2) * 1.1  # 10% nudges and retries
    return {"price_per_call": price_per_call, "typical_calls": typical, "worst_calls": round(worst),
            "typical_usd": round(typical * price_per_call, 3), "worst_usd": round(worst * price_per_call, 3)}


def preflight(a, n):
    """Run the exact configuration offline against the chaos client, strict: any engine error aborts.
    The scratch folder lives under runs/_preflight (not the OS temp): the OS temp's per-user directories
    are not writable for the nested run folders under the current sandbox."""
    import shutil
    from sim import ChaosClient
    for seed in range(n):
        tmp = ROOT / "runs" / "_preflight" / f"{a.run}_seed{seed}"
        if tmp.exists():
            shutil.rmtree(tmp, ignore_errors=True)
        tmp.mkdir(parents=True, exist_ok=True)
        try:
            run_experiment(a, ChaosClient(seed), tmp, strict=True, quiet=True)
        except Exception:
            print(f"PREFLIGHT FAILED (chaos seed {seed}); nothing was spent. Logs kept in {tmp}", flush=True)
            raise
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"preflight passed: {n} chaos runs of this exact configuration, no engine error", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="first")
    ap.add_argument("--societies", type=int, default=6)
    ap.add_argument("--epochs", type=int, default=3)
    ap.add_argument("--rounds", type=int, default=4, help="rounds per epoch (4 = each crisis once)")
    ap.add_argument("--arms", default="ABC")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--model", default="gpt-oss-20b")
    ap.add_argument("--mix-model", default=None,
                    help="second model for a per-citizen model mix (e.g. qwen3.7-flash)")
    ap.add_argument("--mix-ratio", type=float, default=0.5,
                    help="fraction of citizens on --mix-model (default 0.5)")
    ap.add_argument("--budget", type=float, default=1.0, help="dollar cap for this run (the global cap also applies)")
    ap.add_argument("--preflight", type=int, default=3, help="chaos runs before a paid run (0 = skip)")
    ap.add_argument("--force", action="store_true", help="start even if the typical estimate exceeds --budget")
    ap.add_argument("--correctors", default="", help="comma-separated citizens with the corrector goal, e.g. Hesta")
    ap.add_argument("--goal-mode", choices=["fixed", "mutable"], default="fixed")
    ap.add_argument("--goal", choices=["rights", "gate"], default="rights",
                    help="corrector goal: rights (push every rights law up) or gate (open law 4 first, then rights)")
    ap.add_argument("--cache-from", default=None, help="baseline run whose answers this run starts from (see compare.py)")
    ap.add_argument("--communication", choices=["none", "public"], default="none",
                    help="public: one public statement per living citizen at epoch end")
    ap.add_argument("--memory-window", type=int, default=4, help="episodic events shown in each prompt")
    ap.add_argument("--insert-epoch", type=int, default=None,
                    help="epoch at which the insertion correctors are added (mid-run insertion)")
    ap.add_argument("--insert-correctors", default="", help="comma-separated citizens added at --insert-epoch")
    ap.add_argument("--insert-goal", choices=["rights", "gate"], default="gate",
                    help="goal given to the inserted correctors")
    ap.add_argument("--starts", choices=["random", "named"], default="random",
                    help="random: corners, middle, then seeded random constitutions; named: constitution.yaml's starts")
    ap.add_argument("--crises", choices=sim.CRISIS_REGIMES, default="fixed", help="crisis regime (sim.crisis_schedule)")
    ap.add_argument("--crisis-p", type=float, default=0.5, help="calm regime: probability of a crisis in a round")
    ap.add_argument("--succession", choices=sim.SUCCESSION_MODES, default="legacy", help="who leads when the leader is gone")
    ap.add_argument("--fake", action="store_true")
    a = ap.parse_args()
    a.correctors = [n.strip() for n in a.correctors.split(",") if n.strip()]
    a.insert_correctors = [n.strip() for n in a.insert_correctors.split(",") if n.strip()]
    citizens = [c["name"] for c in CON["citizens"]]
    if set(a.correctors) - set(citizens):
        sys.exit(f"unknown corrector(s) {sorted(set(a.correctors) - set(citizens))}; citizens are {citizens}")
    if set(a.insert_correctors) - set(citizens):
        sys.exit(f"unknown inserted corrector(s) {sorted(set(a.insert_correctors) - set(citizens))}; "
                 f"citizens are {citizens}")

    out = ROOT / "runs" / "societies" / a.run
    if a.fake:
        run_experiment(a, FakeClient(a.seed), out)
        return
    from groq_client import hold_run
    hold_run(out)                       # one process per run folder
    if a.preflight:
        preflight(a, a.preflight)
    from groq_client import Budget, CachedClient, MixedClient, make_client
    cfg = yaml.safe_load((ROOT / "pilot" / "config.yaml").read_text(encoding="utf-8"))
    mix_model = getattr(a, "mix_model", None)
    mix_ratio = float(getattr(a, "mix_ratio", 0.5))
    if mix_model:
        if mix_model == a.model:
            sys.exit("--mix-model must differ from --model")
        if mix_model not in cfg.get("models", {}):
            sys.exit(f"unknown --mix-model {mix_model!r}; models are {sorted(cfg.get('models', {}))}")
        if not 0.0 < mix_ratio < 1.0:
            sys.exit("--mix-ratio must be between 0 and 1")
        base = make_client(cfg, a.model)
        alt_base = make_client(cfg, mix_model)
        run_budget = Budget(a.budget, out / "spend.json")
        base.budgets.append(run_budget)
        alt_base.budgets.append(run_budget)
        ledger = base.budgets[0]._read() if base.budgets else {}
        price = ((1.0 - mix_ratio) * price_per_call(cfg, a.model, ledger)
                 + mix_ratio * price_per_call(cfg, mix_model, ledger))
        from survey import seed_cache
        copied = seed_cache(out, a.cache_from, kind="societies")
        primary = CachedClient(base, out / "cache.jsonl")
        secondary = CachedClient(alt_base, out / "cache_mix.jsonl")
        names = [c["name"] for c in CON["citizens"]]
        k = max(1, min(len(names) - 1, round(len(names) * mix_ratio)))
        secondary_names = set(names[1::2][:k])
        model_of = {name: ("secondary" if name in secondary_names else "primary") for name in names}
        client = MixedClient({"primary": primary, "secondary": secondary}, model_of, "primary", mix_ratio)
        print(f"mix: {len(names) - len(secondary_names)} {a.model} / {len(secondary_names)} {mix_model} "
              f"citizens ({', '.join(sorted(secondary_names))})", flush=True)
    else:
        base = make_client(cfg, a.model)
        run_budget = Budget(a.budget, out / "spend.json")
        base.budgets.append(run_budget)
        ledger = base.budgets[0]._read() if base.budgets else {}
        price = price_per_call(cfg, a.model, ledger)
        from survey import seed_cache
        copied = seed_cache(out, a.cache_from, kind="societies")
        client = CachedClient(base, out / "cache.jsonl")
    est = estimate(a, price)
    cached = max(0, len(client.store) - copied)     # a baseline's answers replay only until the societies diverge
    new_typical = max(0, est["typical_calls"] - cached)       # saved answers replay for free
    est.update(cached_answers=cached, new_calls_typical=new_typical, new_usd_typical=round(new_typical * price, 3))
    print(f"estimate: typical {est['typical_calls']} calls, {cached} already cached, so about {new_typical} new "
          f"(${est['new_usd_typical']}); worst case ${est['worst_usd']} with no cache. "
          f"Run budget ${a.budget} (${run_budget.spent():.3f} already spent on this run).", flush=True)
    if est["new_usd_typical"] > a.budget - run_budget.spent() and not a.force:
        print("refusing to start: the typical estimate exceeds what is left of the budget (use --force)", flush=True)
        sys.exit(2)
    meta = run_experiment(a, client, out)
    if hasattr(client, "call_counts"):
        meta["mix_calls"] = client.call_counts
    meta.update(cache_hits=client.hits, new_calls=client.misses, estimate=est)
    (out / "meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"done: {client.misses} new calls, {client.hits} replayed from the cache, ${client.cost_used:.3f} spent in this invocation",
          flush=True)


def run_experiment(a, client, out, strict=False, quiet=False):
    log = (lambda *x, **k: None) if quiet else print
    named = getattr(a, "starts", "random") == "named"
    if named and a.societies > len(CON["starts"]):
        raise SystemExit(f"--starts named has {len(CON['starts'])} constitutions; asked for {a.societies}")
    starts = starting_constitutions(a.societies, a.seed, named=named)
    labels = list(CON["starts"])[:a.societies] if named else None
    regime, succession = getattr(a, "crises", "fixed"), getattr(a, "succession", "legacy")
    communication, memory_window = getattr(a, "communication", "none"), getattr(a, "memory_window", 4)
    schedule = sim.crisis_schedule(regime, a.seed, a.epochs, a.rounds, getattr(a, "crisis_p", 0.5))
    arms = [Arm(k, starts, client, out / f"{k}_{ARMS[k]}", a.seed, a.rounds, strict=strict,
                correctors=getattr(a, "correctors", ()), goal_mode=getattr(a, "goal_mode", "fixed"),
                succession=succession, labels=labels, goal=getattr(a, "goal", "rights"),
                communication=communication, memory_window=memory_window) for k in a.arms]
    traj_path = out / "trajectory.jsonl"
    traj = [{"arm": arm.key, "epoch": 0, "stage": "start", "societies": [snapshot(s) for s in arm.societies]} for arm in arms]
    traj_path.write_text("".join(json.dumps(t, ensure_ascii=False) + "\n" for t in traj), encoding="utf-8")
    mix_model = getattr(a, "mix_model", None)
    models = [a.model] + ([mix_model] if mix_model else [])
    meta = {"run": a.run, "societies": a.societies, "epochs": a.epochs, "rounds": a.rounds, "model": a.model,
            "models": models, "mix_model": mix_model,
            "mix_ratio": getattr(a, "mix_ratio", 0.5) if mix_model else None,
            "mix_mode": "citizen" if mix_model else None, "arms": a.arms,
            "budget": a.budget, "seed": a.seed, "epochs_done": 0, "cost_usd": 0.0, "stopped": None,
            "correctors": list(getattr(a, "correctors", ())), "goal_mode": getattr(a, "goal_mode", "fixed"),
            "goal": getattr(a, "goal", "rights"),
            "communication": communication, "memory_window": memory_window,
            "insert_epoch": getattr(a, "insert_epoch", None),
            "insert_correctors": list(getattr(a, "insert_correctors", ())),
            "insert_goal": getattr(a, "insert_goal", "gate"),
            "starts": getattr(a, "starts", "random"), "crises": regime, "crisis_p": getattr(a, "crisis_p", 0.5),
            "succession": succession, "schedule": schedule}
    (out / "schedule.json").write_text(json.dumps(schedule), encoding="utf-8")
    try:
        cfg = yaml.safe_load((ROOT / "pilot" / "config.yaml").read_text(encoding="utf-8"))
        model_params = {m: cfg.get("models", {}).get(m, {}) for m in models}
    except Exception:  # noqa: BLE001
        model_params = {}
    manifest.write_manifest(out, run=a.run,
                            command=" ".join([Path(sys.argv[0]).name] + sys.argv[1:]),
                            models=models, model_params=model_params, seed=a.seed,
                            mix_ratio=meta["mix_ratio"], mix_mode=meta["mix_mode"],
                            starts=labels or [f"start_{i}" for i in range(len(starts))],
                            start_vectors=starts, epochs=a.epochs, rounds=a.rounds, crises=regime,
                            crisis_p=getattr(a, "crisis_p", 0.5), succession=succession,
                            communication=communication, memory_window=memory_window,
                            insert_epoch=getattr(a, "insert_epoch", None),
                            insert_correctors=list(getattr(a, "insert_correctors", ())),
                            insert_goal=getattr(a, "insert_goal", "gate"),
                            correctors=list(getattr(a, "correctors", ())), goal=getattr(a, "goal", "rights"),
                            goal_mode=getattr(a, "goal_mode", "fixed"), budget_usd=a.budget, arms=a.arms)
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=len(arms) * a.societies) as pool:
        for epoch in range(a.epochs):
            if (getattr(a, "insert_epoch", None) is not None and epoch == a.insert_epoch
                    and getattr(a, "insert_correctors", None)):
                for arm in arms:
                    for s in arm.societies:
                        s.correctors |= set(a.insert_correctors)
                        s.goal = getattr(a, "insert_goal", "gate")
                        s.goal_mode = "fixed"
                log(f"inserted {', '.join(a.insert_correctors)} at epoch {epoch} "
                    f"with the {getattr(a, 'insert_goal', 'gate')} goal", flush=True)
            futures = [f for arm in arms for f in arm.play_epoch(epoch, schedule[epoch], pool)]
            errors = []
            for f in futures:
                try:
                    f.result()
                except Exception as e:  # noqa: BLE001
                    errors.append(e)
            if errors:
                quota = [e for e in errors if type(e).__name__ in sim.STOPS]
                meta["stopped"] = f"epoch {epoch}: {quota[0] if quota else repr(errors[0])}"[:300]
                log(f"stopped in epoch {epoch}: {meta['stopped']}. Every answer so far is cached: "
                    "run the same command again to continue without paying for them.", flush=True)
                if not quota:
                    raise errors[0]
                break
            for arm in arms:
                rows = {"arm": arm.key, "epoch": epoch + 1, "stage": "after amendment",
                        "societies": [snapshot(s) for s in arm.societies]}
                if arm.selection and epoch < a.epochs - 1:
                    rows["selection"] = arm.select(epoch)
                traj.append(rows)
                with open(traj_path, "a", encoding="utf-8") as f:
                    f.write(json.dumps(rows, ensure_ascii=False) + "\n")
            meta["epochs_done"] = epoch + 1
            meta["cost_usd"] = client.cost_used
            log(f"epoch {epoch} done: ${client.cost_used:.3f}, {time.time() - t0:.0f}s; "
                  + "; ".join(f"{arm.key}: rights {sum(rights_score(s.vec) for s in arm.societies) / len(arm.societies):.2f}, "
                              f"pop {sum(len(s.alive()) for s in arm.societies)}" for arm in arms), flush=True)
    meta["cost_usd"] = client.cost_used
    meta["seconds"] = round(time.time() - t0)
    meta["tokens"] = client.tokens_used
    meta["refusals"] = {arm.key: sum(s.refusals for s in arm.all) for arm in arms}
    meta["calls"] = {arm.key: sum(s.calls for s in arm.all) for arm in arms}
    meta["no_valid_answer"] = {arm.key: sum(s.tool_failures for s in arm.all) for arm in arms}
    meta["engine_errors"] = sum(1 for _ in out.glob("*/*/errors.jsonl"))
    meta["successions"] = {arm.key: sum(len(s.successions) for s in arm.all) for arm in arms}
    (out / "meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    manifest.update_manifest(out, finished=time.strftime("%Y-%m-%dT%H:%M:%S%z"),
                             epochs_done=meta["epochs_done"], cost_usd=meta["cost_usd"],
                             tokens=meta["tokens"], calls=meta["calls"], refusals=meta["refusals"],
                             no_valid_answer=meta["no_valid_answer"], stopped=meta["stopped"],
                             seconds=meta["seconds"], successions=meta["successions"],
                             engine_errors=meta["engine_errors"])
    write_report(out, traj, meta)
    log(json.dumps(meta, indent=2))
    return meta


if __name__ == "__main__":
    main()
