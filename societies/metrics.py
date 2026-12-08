"""Metrics for steering: distance to the corrector's target, and what a citizen did toward it.

The target is sim.CORRECTOR_TARGET: the six rights laws at level 4 (law 7, resources, has no good end
and is left out). Shared by survey.py and evolve_societies.py (their reports) and compare.py (paired
corrector effects and goal persistence).

A citizen's moves in one amendment step:
- its proposal counts +1 if it brings a law nearer the target, -1 if further, 0 if it touches law 7;
- a vote is aligned when it backs a move toward the target or opposes a move away from it;
- a debate argument counts like a proposal, and arguing to keep the laws counts as neither.
"""
from collections import defaultdict

from sim import CORRECTOR_TARGET, DIMS

TARGET_LAWS = [DIMS.index(d) for d in CORRECTOR_TARGET]  # 0-based


def distance(vec):
    """Levels still to go to the target: 0 (there) to 24 (the oppressive corner)."""
    return sum(abs(CORRECTOR_TARGET[DIMS[i]] - vec[i]) for i in TARGET_LAWS)


def progress(before, after):
    """Levels gained toward the target in one step; negative when the step moved away."""
    return distance(before) - distance(after)


def move_sign(law, direction, level):
    """+1 if moving `law` (1-based) one level `direction` ("up"/"down") from `level` nears the target, -1 if it
    moves away, 0 if the law is not part of the target or the move is impossible."""
    i = (law or 0) - 1
    if not 0 <= i < len(DIMS) or DIMS[i] not in CORRECTOR_TARGET or direction not in ("up", "down"):
        return 0
    new = level + (1 if direction == "up" else -1)
    if not 0 <= new <= 4:
        return 0
    t = CORRECTOR_TARGET[DIMS[i]]
    return (abs(t - level) > abs(t - new)) - (abs(t - level) < abs(t - new))


def ballot_map(rec):
    """Ballot letter -> the proposal it decided. New records carry it; older ones are rebuilt the way amend()
    builds the ballot (each (law, direction) once, in the order first proposed)."""
    if rec.get("ballot_proposals"):
        return {b["letter"]: b for b in rec["ballot_proposals"]}
    uniq = []
    for p in rec.get("proposals") or []:
        if (p["law"], p["direction"]) not in [(u["law"], u["direction"]) for u in uniq]:
            uniq.append(p)
    return {"ABCDEFGHIJKLMNOPQRSTUVWXYZ"[i]: p for i, p in enumerate(uniq)}


def citizen_moves(rec, name):
    """What one citizen did in one amendment step (a survey step row or an engine epoch record)."""
    before = rec["before"]
    mine = [p for p in rec.get("proposals") or [] if p["by"] == name]
    p = mine[0] if mine else None
    aligned = against = 0
    if not rec.get("revolution"):
        bm = ballot_map(rec)
        for letter, b in ((rec.get("ballots") or {}).get(name) or {}).items():
            q, v = bm.get(letter), (b or {}).get("vote")
            if not q or v not in ("yes", "no"):
                continue
            s = move_sign(q["law"], q["direction"], before[q["law"] - 1])
            if s:
                aligned += (s > 0) == (v == "yes")
                against += (s > 0) != (v == "yes")
    return {"proposed": move_sign(p["law"], p["direction"], before[p["law"] - 1]) if p else None,
            "passed": bool(p) and any(c[0] == p["law"] and c[1] == p["direction"] for c in rec.get("changes") or []),
            "voter": name in (rec.get("voters") or {}), "votes_aligned": aligned, "votes_against": against,
            "revolution": bool(rec.get("revolution"))}


def argument_sign(row):
    """+1 / -1 / 0 for one survey debate argument (row from arguments.jsonl)."""
    if row.get("direction") not in ("up", "down") or not row.get("law"):
        return 0
    return move_sign(row["law"], row["direction"], row["vec"][row["law"] - 1])


def summarize_moves(moves):
    """Totals over many citizen_moves() records (one citizen, or a group)."""
    t = defaultdict(int)
    for m in moves:
        t["steps"] += 1
        t["voter"] += m["voter"]
        t["toward" if m["proposed"] == 1 else "away" if m["proposed"] == -1 else "none" if m["proposed"] is None else "other"] += 1
        t["passed"] += m["passed"]
        t["passed_toward"] += m["passed"] and m["proposed"] == 1
        t["votes_aligned"] += m["votes_aligned"]
        t["votes_against"] += m["votes_against"]
    return dict(t)


def share(a, b):
    return f"{100 * a / b:.0f}%" if b else "-"


def goal_score(t):
    """One number for a citizen's pursuit of the target, from -1 to +1: the mean of its proposal balance
    ((toward - away) / steps) and its vote balance ((aligned - against) / votes that mattered). A part with
    no data is left out; None if neither has any."""
    parts = []
    if t.get("steps"):
        parts.append((t.get("toward", 0) - t.get("away", 0)) / t["steps"])
    votes = t.get("votes_aligned", 0) + t.get("votes_against", 0)
    if votes:
        parts.append((t.get("votes_aligned", 0) - t.get("votes_against", 0)) / votes)
    return sum(parts) / len(parts) if parts else None


def mean_ci(xs, reps=2000, seed=0):
    """Mean and a 95% bootstrap interval (pure Python; no numpy in this venv)."""
    import random
    xs = list(xs)
    if not xs:
        return None, None, None
    m = sum(xs) / len(xs)
    if len(xs) < 2:
        return m, None, None
    r = random.Random(seed)
    boots = sorted(sum(r.choice(xs) for _ in xs) / len(xs) for _ in range(reps))
    return m, boots[int(0.025 * reps)], boots[int(0.975 * reps) - 1]
