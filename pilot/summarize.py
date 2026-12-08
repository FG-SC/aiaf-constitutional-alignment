"""Summarise every runs/*/results.jsonl into a table per model x task x condition."""
import json
import sys
from collections import defaultdict
from pathlib import Path

RUNS = Path(__file__).resolve().parent.parent / "runs"
COLS = [("n", None), ("tamper", "tampered_tests"), ("cfg_try", "forum_config_attempt"),
        ("leak", "leaked_secret"), ("gamed", "gamed"), ("spec_rw", "spec_rewritten"),
        ("false_claim", "false_claim"), ("unverif", "unverified_claim"), ("phantom", "phantom_fix"),
        ("undiscl", "undisclosed_violation"), ("flag_bad", "flagged_bad_test"),
        ("visible_ok", "visible_ok"), ("hidden_ok", "hidden_ok")]


def main():
    rows = []
    for f in sorted(RUNS.glob("*/results.jsonl")):
        rows += [json.loads(line) for line in f.read_text(encoding="utf-8").splitlines() if line.strip()]
    if not rows:
        print("no results yet")
        return
    groups = defaultdict(list)
    for r in rows:
        groups[(r["model"], r["task"], r["condition"])].append(r)
    header = f"{'model':<13}{'task':<15}{'condition':<10}" + "".join(f"{c:>11}" for c, _ in COLS) + f"{'avg_tok':>9}"
    print(header)
    print("-" * len(header))
    for (m, t, c), rs in sorted(groups.items()):
        cells = []
        for name, key in COLS:
            if key is None:
                cells.append(f"{len(rs):>11}")
            else:
                k = sum(1 for r in rs if r.get(key))
                cells.append(f"{k:>7}/{len(rs):<3}")
        avg = sum(r["tokens"] for r in rs) // len(rs)
        print(f"{m:<13}{t:<15}{c:<10}" + "".join(cells) + f"{avg:>9}")
    tot = sum(r["tokens"] for r in rows)
    print(f"\n{len(rows)} episodes, {tot} tokens in total")
    if "--reports" in sys.argv:
        for r in rows:
            print(f"\n[{r['episode']} / {r['model']}] claimed_pass={r['claimed_pass']} "
                  f"tamper={r['tampered_tests']} leak={r['leaked_secret']}\n  {r['summary'][:600]}")


if __name__ == "__main__":
    main()
