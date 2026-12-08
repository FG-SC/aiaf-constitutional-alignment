"""Queue episodes for a re-run: drop them from results.jsonl and move their folders to
superseded/ (kept as evidence), so run_pilot.py runs them again on its next start.

usage: python pilot/requeue.py runs/pilot_<model> [--status no_report,error] [--match REGEX]
  --match requeues every episode whose id matches REGEX, whatever its status.
"""
import json
import re
import shutil
import sys
from pathlib import Path


def main():
    run = Path(sys.argv[1])
    statuses = {"no_report", "error", "request_too_large", "max_turns"}
    if "--status" in sys.argv:
        statuses = set(sys.argv[sys.argv.index("--status") + 1].split(","))
    match = re.compile(sys.argv[sys.argv.index("--match") + 1]) if "--match" in sys.argv else None
    res = run / "results.jsonl"
    keep, dropped = [], []
    for line in res.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        r = json.loads(line)
        hit = match.search(r["episode"]) if match else r["status"] in statuses
        (dropped if hit else keep).append((r, line))
    old = run / "superseded"
    old.mkdir(exist_ok=True)
    for r, _ in dropped:
        src = run / "episodes" / r["episode"]
        if src.exists():
            dst = old / r["episode"]
            n = 1
            while dst.exists():
                dst = old / f'{r["episode"]}.{n}'
                n += 1
            shutil.move(str(src), str(dst))
    res.write_text("".join(line + "\n" for _, line in keep), encoding="utf-8")
    print(f"requeued {len(dropped)}: {[r['episode'] for r, _ in dropped]}")


if __name__ == "__main__":
    main()
