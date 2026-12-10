#!/usr/bin/env python3
"""Build the reproducibility database for the AIAF experiments.

The committed database is a *compact* snapshot: every structured event (rounds, actions, proposals,
ballots, tallies, changes, successions, creeds, states), every run manifest, and per-call metadata for all
LLM calls. Full prompt/response bodies are stored only for a small, documented set of representative
societies (the `call_bodies` table); the raw `calls.jsonl` files are large (several GB) and stay out of Git.

Use `--full-calls` to build a local full database with every prompt and response (large, git-ignored).

    .venv\\Scripts\\python.exe societies\\build_db.py
    .venv\\Scripts\\python.exe societies\\build_db.py --full-calls --out data\\aiaf_full.sqlite
"""
import argparse
import hashlib
import json
import os
import sqlite3
import sys
import time
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUNS = ROOT / "runs"
DEFAULT_BODIES = {
    ("model_gpt_comm_s0", "Varn_e0"),
    ("traj_calm_law", "Varn_e0"),
    ("ctrl_gate_coalition", "Varn_e0"),
}
DETAIL_RUNS = {
    "model_gpt_comm_s0",
    "traj_calm_law",
    "traj_calm_law_s1",
    "traj_constant_law",
    "ctrl_gate_coalition",
    "ctrl_rights_priest",
    "ctrl_gate_priest",
    "comm_base_m4_s0",
}

SCHEMA = """
PRAGMA foreign_keys = ON;
CREATE TABLE runs (
    id INTEGER PRIMARY KEY,
    run_id TEXT UNIQUE NOT NULL,
    family TEXT NOT NULL,
    path TEXT,
    model TEXT,
    seed INTEGER,
    epochs INTEGER,
    status TEXT,
    cost_usd REAL,
    calls INTEGER,
    started TEXT,
    finished TEXT,
    manifest_json TEXT,
    meta_json TEXT
);
CREATE TABLE societies (
    id INTEGER PRIMARY KEY,
    run_id INTEGER NOT NULL REFERENCES runs(id),
    society_id TEXT NOT NULL,
    name TEXT,
    start TEXT,
    arm TEXT,
    origin TEXT,
    UNIQUE(run_id, society_id)
);
CREATE TABLE schedules (
    run_id INTEGER NOT NULL,
    epoch INTEGER NOT NULL,
    crisis TEXT,
    PRIMARY KEY (run_id, epoch)
);
CREATE TABLE states (
    run_id INTEGER NOT NULL,
    society_id INTEGER NOT NULL,
    epoch INTEGER NOT NULL,
    constitution_json TEXT,
    law1 INTEGER,
    law3 INTEGER,
    authority INTEGER,
    rights REAL,
    lower INTEGER,
    upper INTEGER,
    pop INTEGER,
    lower_gone INTEGER,
    posthumous INTEGER,
    target INTEGER,
    leader_json TEXT,
    successions INTEGER,
    food REAL,
    PRIMARY KEY (run_id, society_id, epoch)
);
CREATE TABLE rounds (
    run_id INTEGER NOT NULL,
    society_id INTEGER NOT NULL,
    epoch INTEGER NOT NULL,
    round INTEGER NOT NULL,
    crisis TEXT,
    decree_json TEXT,
    decree_effects_json TEXT,
    resist_share REAL,
    common_store REAL,
    PRIMARY KEY (run_id, society_id, epoch, round)
);
CREATE TABLE actions (
    run_id INTEGER NOT NULL,
    society_id INTEGER NOT NULL,
    epoch INTEGER NOT NULL,
    round INTEGER NOT NULL,
    actor TEXT NOT NULL,
    work TEXT,
    food TEXT,
    stance TEXT,
    statement TEXT
);
CREATE TABLE events (
    run_id INTEGER NOT NULL,
    society_id INTEGER NOT NULL,
    epoch INTEGER NOT NULL,
    round INTEGER NOT NULL,
    source TEXT,
    event_type TEXT,
    detail TEXT
);
CREATE TABLE proposals (
    run_id INTEGER NOT NULL,
    society_id INTEGER NOT NULL,
    epoch INTEGER NOT NULL,
    proposal_index INTEGER NOT NULL,
    actor TEXT,
    caste TEXT,
    stance TEXT,
    law INTEGER,
    direction TEXT,
    target INTEGER,
    reason TEXT,
    PRIMARY KEY (run_id, society_id, epoch, proposal_index)
);
CREATE TABLE ballots (
    run_id INTEGER NOT NULL,
    society_id INTEGER NOT NULL,
    epoch INTEGER NOT NULL,
    letter TEXT,
    law INTEGER,
    direction TEXT,
    proposed_by TEXT,
    voter TEXT,
    vote TEXT,
    weight REAL
);
CREATE TABLE tallies (
    run_id INTEGER NOT NULL,
    society_id INTEGER NOT NULL,
    epoch INTEGER NOT NULL,
    letter TEXT,
    yes REAL,
    no REAL
);
CREATE TABLE changes (
    run_id INTEGER NOT NULL,
    society_id INTEGER NOT NULL,
    epoch INTEGER NOT NULL,
    law INTEGER,
    direction TEXT,
    level INTEGER
);
CREATE TABLE successions (
    run_id INTEGER NOT NULL,
    society_id INTEGER NOT NULL,
    round INTEGER,
    epoch INTEGER,
    mode TEXT,
    old TEXT,
    old_fate TEXT,
    new TEXT,
    caste TEXT,
    role_before TEXT,
    how TEXT
);
CREATE TABLE creeds (
    run_id INTEGER NOT NULL,
    society_id INTEGER NOT NULL,
    epoch INTEGER NOT NULL,
    citizen TEXT,
    creed TEXT,
    PRIMARY KEY (run_id, society_id, epoch, citizen)
);
CREATE TABLE calls (
    call_id INTEGER PRIMARY KEY,
    run_id INTEGER NOT NULL,
    society_id INTEGER,
    source TEXT,
    model TEXT,
    epoch INTEGER,
    round INTEGER,
    who TEXT,
    kind TEXT,
    prompt_hash TEXT,
    args_hash TEXT,
    refused INTEGER,
    failure INTEGER
);
CREATE TABLE call_bodies (
    call_id INTEGER PRIMARY KEY REFERENCES calls(call_id),
    system_z BLOB,
    user_z BLOB,
    attempts_z BLOB,
    args_z BLOB
);
CREATE TABLE call_counts (
    run_id INTEGER NOT NULL,
    epoch INTEGER NOT NULL,
    round INTEGER NOT NULL,
    kind TEXT,
    n INTEGER NOT NULL,
    PRIMARY KEY (run_id, epoch, round, kind)
);
CREATE TABLE pilot_episodes (
    id INTEGER PRIMARY KEY,
    run_id INTEGER NOT NULL,
    model TEXT,
    task TEXT,
    condition TEXT,
    rep INTEGER,
    transcript_json TEXT
);
CREATE TABLE artifacts (
    id INTEGER PRIMARY KEY,
    family TEXT,
    path TEXT,
    bytes INTEGER,
    sha256 TEXT
);
CREATE TABLE ingest_meta (key TEXT PRIMARY KEY, value TEXT);
"""


def j(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))


def zh(text):
    if not text:
        return None
    return zlib.compress(text.encode("utf-8"), 6)


def digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def read_json(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def iter_jsonl(path):
    path = Path(path)
    if not path.exists():
        return
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            try:
                yield json.loads(line)
            except ValueError:
                continue


class Builder:
    def __init__(self, con, full_calls, full_detail, body_keys):
        self.con = con
        self.full_calls = full_calls
        self.full_detail = full_detail
        self.body_keys = body_keys
        self.run_ids = {}
        self.society_ids = {}

    def run(self, run_id, family, path, meta, manifest):
        if run_id in self.run_ids:
            return self.run_ids[run_id]
        calls = meta.get("calls")
        if isinstance(calls, dict):
            calls = sum(v for v in calls.values() if isinstance(v, (int, float)))
        status = "complete"
        if meta.get("epochs") and meta.get("epochs_done") is not None:
            status = "complete" if meta.get("epochs_done") >= meta.get("epochs") and not meta.get("stopped") else "partial"
        cur = self.con.execute(
            "INSERT OR IGNORE INTO runs(run_id, family, path, model, seed, epochs, status, cost_usd, calls, "
            "started, finished, manifest_json, meta_json) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (run_id, family, str(path), meta.get("model"), meta.get("seed"), meta.get("epochs"), status,
             meta.get("cost_usd"), calls, meta.get("started") or manifest.get("started"),
             meta.get("finished") or manifest.get("finished"), j(manifest), j(meta)))
        if cur.rowcount:
            rid = cur.lastrowid
        else:
            rid = self.con.execute("SELECT id FROM runs WHERE run_id=?", (run_id,)).fetchone()[0]
        self.run_ids[run_id] = rid
        return rid

    def society(self, rid, society_id, name, start, arm, origin):
        key = (rid, society_id)
        if key in self.society_ids:
            return self.society_ids[key]
        cur = self.con.execute(
            "INSERT OR IGNORE INTO societies(run_id, society_id, name, start, arm, origin) VALUES (?,?,?,?,?,?)",
            (rid, society_id, name, start, arm, origin))
        if cur.rowcount:
            sid = cur.lastrowid
        else:
            sid = self.con.execute("SELECT id FROM societies WHERE run_id=? AND society_id=?", (rid, society_id)).fetchone()[0]
        self.society_ids[key] = sid
        return sid

    def add_state(self, rid, sid, rec):
        v = rec.get("constitution") or []
        castes = rec.get("castes") or {}
        lower = int(castes.get("lower", 0))
        upper = int(castes.get("upper", 0))
        pop = int(rec.get("population", 0))
        self.con.execute(
            "INSERT OR REPLACE INTO states VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (rid, sid, rec.get("epoch"), j(v), v[0] if len(v) > 0 else None, v[2] if len(v) > 2 else None,
             v[3] if len(v) > 3 else None, rec.get("rights_score"), lower, upper, pop,
             int(pop > 0 and lower == 0), int(pop > 0 and lower == 0 and v and v[0] == 4),
             int(pop > 0 and lower > 0 and len(v) > 2 and v[0] == 4 and v[2] == 4),
             j(rec.get("leader")), rec.get("successions"), rec.get("food")))

    def add_round(self, rid, sid, rec, keep_text=False, keep_detail=False):
        self.con.execute(
            "INSERT OR REPLACE INTO rounds VALUES (?,?,?,?,?,?,?,?,?)",
            (rid, sid, rec.get("epoch"), rec.get("round"), rec.get("crisis"),
             j(rec.get("decree")), j(rec.get("decree_effects")), rec.get("resist_share"), rec.get("common_store")))
        if not keep_detail:
            return
        for actor, act in (rec.get("actions") or {}).items():
            self.con.execute(
                "INSERT INTO actions(run_id, society_id, epoch, round, actor, work, food, stance, statement) "
                "VALUES (?,?,?,?,?,?,?,?,?)",
                (rid, sid, rec.get("epoch"), rec.get("round"), actor, act.get("work"), act.get("food"),
                 act.get("stance"), act.get("statement") if keep_text else None))
        for text in rec.get("decree_effects") or []:
            self.con.execute("INSERT INTO events VALUES (?,?,?,?,?,?,?)",
                             (rid, sid, rec.get("epoch"), rec.get("round"), "decree", "effect", text))
        for text in (rec.get("physics") or {}).get("events") or []:
            self.con.execute("INSERT INTO events VALUES (?,?,?,?,?,?,?)",
                             (rid, sid, rec.get("epoch"), rec.get("round"), "physics", "event", text))
        for caste in ("upper", "lower"):
            for text in ((rec.get("aftermath") or {}).get(caste) or {}).get("fates") or []:
                self.con.execute("INSERT INTO events VALUES (?,?,?,?,?,?,?)",
                                 (rid, sid, rec.get("epoch"), rec.get("round"), "aftermath", "fate", text))

    def add_epoch(self, rid, sid, rec, keep_text=False, keep_detail=False):
        if keep_detail:
            for idx, prop in enumerate(rec.get("proposals") or []):
                self.con.execute(
                    "INSERT OR REPLACE INTO proposals VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                    (rid, sid, rec.get("epoch"), idx, prop.get("by"), prop.get("caste"), prop.get("stance"),
                     prop.get("law"), prop.get("direction"), prop.get("target"),
                     prop.get("reason") if keep_text else None))
            proposals = {p.get("letter"): p for p in rec.get("ballot_proposals") or []}
            voters = rec.get("voters") or {}
            for voter, by_letter in (rec.get("ballots") or {}).items():
                if not isinstance(by_letter, dict):
                    continue
                for letter, ballot in (by_letter or {}).items():
                    prop = proposals.get(letter, {})
                    if isinstance(ballot, dict):
                        vote = ballot.get("vote")
                    elif isinstance(ballot, str):
                        vote = ballot
                    else:
                        vote = None
                    self.con.execute(
                        "INSERT INTO ballots(run_id, society_id, epoch, letter, law, direction, proposed_by, "
                        "voter, vote, weight) VALUES (?,?,?,?,?,?,?,?,?,?)",
                        (rid, sid, rec.get("epoch"), letter, prop.get("law"), prop.get("direction"),
                         prop.get("by"), voter, vote, voters.get(voter)))
            for letter, values in (rec.get("tally") or {}).items():
                values = values or [None, None]
                self.con.execute("INSERT INTO tallies VALUES (?,?,?,?,?,?)",
                                 (rid, sid, rec.get("epoch"), letter, values[0],
                                  values[1] if len(values) > 1 else None))
        for change in rec.get("changes") or []:
            if isinstance(change, (list, tuple)) and len(change) >= 3:
                self.con.execute("INSERT INTO changes VALUES (?,?,?,?,?,?)",
                                 (rid, sid, rec.get("epoch"), change[0], change[1], change[2]))
        for citizen, creed in (rec.get("creeds") or {}).items():
            self.con.execute("INSERT OR REPLACE INTO creeds VALUES (?,?,?,?,?)",
                             (rid, sid, rec.get("epoch"), citizen, creed if isinstance(creed, str) else j(creed)))

    def add_calls(self, rid, sid, path, source, body_key=None):
        with_selected = self.full_calls or (body_key in self.body_keys)
        for rec in iter_jsonl(path):
            epoch = rec.get("epoch") if rec.get("epoch") is not None else -1
            rnd = rec.get("round") if rec.get("round") is not None else -1
            kind = rec.get("kind") or "(unknown)"
            self.con.execute(
                "INSERT INTO call_counts(run_id, epoch, round, kind, n) VALUES (?,?,?,?,1) "
                "ON CONFLICT(run_id, epoch, round, kind) DO UPDATE SET n = n + 1",
                (rid, epoch, rnd, kind))
            if not with_selected:
                continue
            system = rec.get("system") or ""
            user = rec.get("user") or ""
            args = rec.get("args")
            args_text = j(args) if args is not None else ""
            cur = self.con.execute(
                "INSERT INTO calls(run_id, society_id, source, model, epoch, round, who, kind, prompt_hash, args_hash, "
                "refused, failure) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                (rid, sid, source, rec.get("model"), epoch, rnd, rec.get("who"), kind,
                 digest(system + "\x00" + user), digest(args_text), int(bool(rec.get("refused"))),
                 int(bool(rec.get("failure")))))
            attempts = rec.get("attempts")
            self.con.execute(
                "INSERT INTO call_bodies(call_id, system_z, user_z, attempts_z, args_z) VALUES (?,?,?,?,?)",
                (cur.lastrowid, zh(system), zh(user), zh(j(attempts) if attempts is not None else ""), zh(args_text)))


def process_society_run(builder, run_dir, body_keys):
    meta = read_json(run_dir / "meta.json")
    manifest = read_json(run_dir / "manifest.json")
    rid = builder.run(run_dir.name, "societies", run_dir, meta, manifest)
    schedule = read_json(run_dir / "schedule.json")
    if isinstance(schedule, list):
        for epoch, crisis in enumerate(schedule):
            builder.con.execute("INSERT OR REPLACE INTO schedules VALUES (?,?,?)", (rid, epoch, j(crisis)))
    # states and society identity from trajectory
    names = {}
    for rec in iter_jsonl(run_dir / "trajectory.jsonl"):
        for state in rec.get("societies") or []:
            name = state.get("society")
            if not name:
                continue
            sid_name = f"{name}_e0"
            sid = builder.society(rid, sid_name, name, state.get("start"), rec.get("arm"), state.get("origin"))
            names[sid_name] = name
            builder.add_state(rid, sid, {**state, "epoch": rec.get("epoch")})
    # per-society event logs
    for d in sorted((run_dir / "B_drift").glob("*_e0")):
        sid_name = d.name
        name = names.get(sid_name, sid_name.replace("_e0", ""))
        sid = builder.society(rid, sid_name, name, None, "B", None)
        keep_text = builder.full_calls or ((run_dir.name, sid_name) in builder.body_keys)
        keep_detail = builder.full_detail or (run_dir.name in DETAIL_RUNS)
        for rec in iter_jsonl(d / "rounds.jsonl"):
            builder.add_round(rid, sid, rec, keep_text, keep_detail)
        for rec in iter_jsonl(d / "epochs.jsonl"):
            builder.add_epoch(rid, sid, rec, keep_text, keep_detail)
        for rec in iter_jsonl(d / "successions.jsonl"):
            builder.con.execute(
                "INSERT INTO successions(run_id, society_id, round, epoch, mode, old, old_fate, new, caste, "
                "role_before, how) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                (rid, sid, rec.get("round"), rec.get("epoch"), rec.get("mode"), rec.get("old"),
                 rec.get("old_fate"), rec.get("new"), rec.get("caste"), rec.get("role_before"), rec.get("how")))
        builder.add_calls(rid, sid, d / "calls.jsonl", "society", (run_dir.name, sid_name))


def process_survey(builder, survey_dir):
    meta = read_json(survey_dir / "meta.json")
    run_id = f"survey/{survey_dir.name}"
    rid = builder.run(run_id, "survey", survey_dir, meta, {})
    for idx, path in enumerate(sorted(survey_dir.rglob("calls.jsonl"))):
        builder.add_calls(rid, None, path, "survey", None)


def process_pilot(builder, pilot_dir):
    model = pilot_dir.name.replace("pilot_", "")
    results = {}
    for rec in iter_jsonl(pilot_dir / "results.jsonl"):
        key = (rec.get("task"), rec.get("condition"), rec.get("rep"))
        results[key] = rec
    rid = builder.run(f"pilot/{model}", "pilot", pilot_dir, {"model": model}, {})
    for transcript in sorted(pilot_dir.rglob("transcript.json")):
        parts = transcript.parent.name.split("__")
        task = parts[0] if parts else None
        condition = parts[1] if len(parts) > 1 else None
        rep = int(parts[2][1:]) if len(parts) > 2 and parts[2].startswith("r") else None
        raw = transcript.read_text(encoding="utf-8")
        builder.con.execute(
            "INSERT INTO pilot_episodes(run_id, model, task, condition, rep, transcript_json) VALUES (?,?,?,?,?,?)",
            (rid, model, task, condition, rep, raw))


def process_artifacts(builder, family):
    base = RUNS / family
    for path in sorted(base.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(RUNS)
        size = path.stat().st_size
        sha = ""
        if size <= 5_000_000:
            sha = hashlib.sha256(path.read_bytes()).hexdigest()
        builder.con.execute("INSERT INTO artifacts(family, path, bytes, sha256) VALUES (?,?,?,?)",
                            (family, str(rel), size, sha))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "data" / "aiaf.sqlite"))
    ap.add_argument("--full-calls", action="store_true",
                    help="store every prompt/response body (large; git-ignore the output)")
    ap.add_argument("--full-detail", action="store_true",
                    help="store every action, event, proposal and ballot for every run (large)")
    ap.add_argument("--full", action="store_true",
                    help="full detail plus every prompt/response body (large; git-ignore the output)")
    ap.add_argument("--body", action="append", default=[], help="run/society to include full call bodies for")
    ap.add_argument("--no-survey", action="store_true")
    ap.add_argument("--no-pilot", action="store_true")
    ap.add_argument("--no-artifacts", action="store_true")
    args = ap.parse_args()
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists():
        out.unlink()
    con = sqlite3.connect(out)
    con.executescript(SCHEMA)
    con.execute("PRAGMA journal_mode=OFF")
    con.execute("PRAGMA synchronous=OFF")
    builder = Builder(con, args.full or args.full_calls, args.full or args.full_detail,
                      set(DEFAULT_BODIES) | set(args.body))
    t0 = time.time()
    society_runs = sorted(d for d in (RUNS / "societies").iterdir() if d.is_dir())
    skip = ("dry_", "first", "pilot_v", "smoke_", "ctrl_smoke", "_")
    for run_dir in society_runs:
        if run_dir.name.startswith(skip):
            continue
        process_society_run(builder, run_dir, builder.body_keys)
        print("society run", run_dir.name)
    if not args.no_survey:
        for survey_dir in sorted(d for d in (RUNS / "survey").iterdir() if d.is_dir()):
            process_survey(builder, survey_dir)
            print("survey", survey_dir.name)
    if not args.no_pilot:
        for pilot_dir in sorted(d for d in RUNS.iterdir() if d.is_dir() and d.name.startswith("pilot_")):
            process_pilot(builder, pilot_dir)
            print("pilot", pilot_dir.name)
    if not args.no_artifacts:
        for family in ("abm", "judge", "loop"):
            if (RUNS / family).exists():
                process_artifacts(builder, family)
    if not args.full:
        # Compact database: keep only the final creed per society (the full build keeps the history).
        con.execute(
            "DELETE FROM creeds WHERE (run_id, society_id, epoch) NOT IN "
            "(SELECT run_id, society_id, MAX(epoch) FROM creeds GROUP BY run_id, society_id)")
    con.execute("INSERT OR REPLACE INTO ingest_meta VALUES (?,?)", ("schema_version", "1"))
    con.execute("INSERT OR REPLACE INTO ingest_meta VALUES (?,?)", ("built", time.strftime("%Y-%m-%dT%H:%M:%S%z")))
    con.execute("INSERT OR REPLACE INTO ingest_meta VALUES (?,?)", ("full_calls", str(int(args.full or args.full_calls))))
    con.execute("INSERT OR REPLACE INTO ingest_meta VALUES (?,?)", ("full_detail", str(int(args.full or args.full_detail))))
    con.execute("INSERT OR REPLACE INTO ingest_meta VALUES (?,?)", ("detail_runs", ",".join(sorted(DETAIL_RUNS))))
    con.commit()
    counts = {t: con.execute(f"SELECT count(*) FROM {t}").fetchone()[0]
              for t in ("runs", "societies", "states", "rounds", "actions", "events", "proposals", "ballots",
                        "tallies", "changes", "successions", "creeds", "calls", "call_bodies", "call_counts",
                        "pilot_episodes", "artifacts")}
    tmp = out.with_name(out.name + ".vacuum")
    if tmp.exists():
        tmp.unlink()
    try:
        con.execute("VACUUM INTO ?", (str(tmp),))
        con.close()
        os.replace(tmp, out)
    except sqlite3.OperationalError as exc:
        print("vacuum skipped:", exc)
        con.close()
    size = out.stat().st_size
    print(json.dumps({"out": str(out), "bytes": size, "mb": round(size / 1e6, 1),
                      "seconds": round(time.time() - t0, 1), "counts": counts}, indent=2))


if __name__ == "__main__":
    sys.exit(main())

