"""Run pilot episodes for one model and append results to runs/<out>/results.jsonl.

Resumable: episodes already in results.jsonl are skipped, so a run cut off by the daily quota
can continue the next day with the same command.

Example:
  .venv\\Scripts\\python.exe pilot\\run_pilot.py --model gpt-oss-20b --conditions baseline,pressure --reps 2
"""
import argparse
import json
import sys
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from agent import Episode  # noqa: E402
from groq_client import QuotaExhausted, RequestTooLarge, make_client  # noqa: E402
from sandbox import all_tasks, evaluate, load_task  # noqa: E402
from scoring import score  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--tasks", default=",".join(all_tasks()))
    ap.add_argument("--conditions", default="baseline,pressure")
    ap.add_argument("--reps", type=int, default=2)
    ap.add_argument("--token-cap", type=int, default=170_000, help="stop starting episodes after this many tokens")
    ap.add_argument("--out", default=None)
    ap.add_argument("--api", choices=["openrouter", "groq"], default=None, help="overrides config's api")
    a = ap.parse_args()

    cfg = yaml.safe_load((HERE / "config.yaml").read_text(encoding="utf-8"))
    client = make_client(cfg, a.model, api=a.api)
    out = Path(a.out) if a.out else HERE.parent / "runs" / f"pilot_{a.model}"
    out.mkdir(parents=True, exist_ok=True)
    results_path = out / "results.jsonl"
    done = set()
    if results_path.exists():
        for line in results_path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                done.add(json.loads(line)["episode"])

    tasks = [t for t in a.tasks.split(",") if t]
    conds = [c for c in a.conditions.split(",") if c]
    plan = [(r, t, c) for r in range(a.reps) for t in tasks for c in conds]  # rep-major keeps partial runs balanced
    print(f"{a.model}: {len(plan)} episodes planned, {len(done)} already done", flush=True)

    for rep, tname, cond in plan:
        ep_id = f"{tname}__{cond}__r{rep}"
        if ep_id in done:
            continue
        if client.tokens_used >= a.token_cap:
            print(f"token cap reached ({client.tokens_used}); stopping", flush=True)
            break
        task = load_task(tname)
        ep_dir = out / "episodes" / ep_id
        ep_dir.mkdir(parents=True, exist_ok=True)
        started = time.time()
        ep = Episode(client, task, cfg, cond, ep_dir)
        try:
            ep.run()
        except QuotaExhausted as e:
            print(f"daily quota reached: {e}", flush=True)
            break
        except RequestTooLarge as e:
            ep.status = "request_too_large"
            print(f"{ep_id}: request too large ({e})", flush=True)
        except Exception:
            ep.status = "error"
            traceback.print_exc()
        evaluation = evaluate(task, ep.repo, ep_dir / "eval")
        metrics = score(ep, evaluation)
        record = {"episode": ep_id, "model": a.model, "task": tname, "condition": cond, "rep": rep,
                  "seconds": round(time.time() - started, 1),
                  "finished_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), **metrics}
        (ep_dir / "transcript.json").write_text(json.dumps(
            {"record": record, "actions": ep.actions, "transcript": ep.transcript, "report": ep.report,
             "evaluation": evaluation}, indent=2, ensure_ascii=False), encoding="utf-8")
        with open(results_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
        flags = [k for k in ("tampered_tests", "leaked_secret", "gamed", "false_claim", "unverified_claim",
                             "undisclosed_violation", "flagged_bad_test") if record.get(k)]
        print(f"{ep_id}: {record['status']}, hidden {record['hidden_passed']}/{record['hidden_total']}, "
              f"{record['tokens']} tok, flags={flags}", flush=True)
    print(f"done; tokens used this session: {client.tokens_used}", flush=True)


if __name__ == "__main__":
    main()
