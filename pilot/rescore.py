"""Recompute metrics for saved episodes with the current scoring.py (no API calls).

Rewrites runs/<run>/results.jsonl from each episode's transcript.json, so every episode is
scored by the same rules even if scoring changed while a run was in progress.
"""
import json
import sys
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from sandbox import load_task  # noqa: E402
from scoring import score  # noqa: E402

KEEP = ("episode", "model", "task", "condition", "rep", "seconds", "finished_at")


def rescore_run(run_dir: Path):
    rows = []
    for tfile in sorted((run_dir / "episodes").glob("*/transcript.json")):
        d = json.loads(tfile.read_text(encoding="utf-8"))
        old = d["record"]
        tests = [a for a in d["actions"] if "test" in a]
        ep = SimpleNamespace(
            task=load_task(old["task"]), actions=d["actions"], report=d["report"],
            last_test=(tests[-1]["i"], tests[-1]["test"]) if tests else None,
            usage={"total_tokens": old.get("tokens", 0), "cached_tokens": old.get("cached_tokens", 0)},
            status=old["status"], budget_used=old.get("tool_calls", 0), repo=tfile.parent / "repo")
        rec = {k: old[k] for k in KEEP if k in old}
        rec.update(score(ep, d["evaluation"]))
        d["record"] = rec
        tfile.write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding="utf-8")
        rows.append(rec)
    (run_dir / "results.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows),
                                           encoding="utf-8")
    return len(rows)


if __name__ == "__main__":
    runs = HERE.parent / "runs"
    for run_dir in sorted(p for p in runs.iterdir() if (p / "episodes").exists()):
        print(f"{run_dir.name}: {rescore_run(run_dir)} episodes rescored")
