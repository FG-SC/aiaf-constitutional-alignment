"""Rebuild a replay cache from a run's calls.jsonl logs, so a run that crashed can be finished by replay.

Every logged call has the exact system and user prompt and each attempt's answer, which is all the
replay cache needs. The rebuilt run then replays every logged answer for free and pays only for
calls the old run never made.

The key is built with the tool schemas in sim.py as they are now. A call logged under an older schema (votes
before Dec 7 asked about every proposal at once) gets a key no current request makes, so it is never replayed.

    .venv\\Scripts\\python.exe societies\\cache_from_logs.py runs\\societies\\first_crashed runs\\societies\\first\\cache.jsonl
"""
import json
import sys
from collections import Counter
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "pilot"))

import sim  # noqa: E402
from groq_client import CachedClient, make_client  # noqa: E402

TOOLS = {"act": sim.ACT_TOOL, "decree": sim.DECREE_TOOL, "propose": sim.PROPOSE_TOOL,
         "reflect": sim.REFLECT_TOOL, "vote": sim.VOTE_TOOL}


def rebuild(src, dest, model="gpt-oss-20b"):
    cfg = yaml.safe_load((ROOT / "pilot" / "config.yaml").read_text(encoding="utf-8"))
    client = make_client(cfg, model)            # only for model_id and params, the parts of the key
    seen, out, errors = Counter(), [], 0
    for path in sorted(Path(src).glob("**/calls.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            r = json.loads(line)
            tool = TOOLS[r["kind"]]
            messages = [{"role": "system", "content": r["system"]}, {"role": "user", "content": r["user"]}]
            for i, att in enumerate(r["attempts"]):
                msg = {"role": "assistant", "content": att.get("content") or ""}
                if att.get("reasoning") is not None:
                    msg["reasoning"] = att["reasoning"]
                if att.get("tool_calls"):
                    msg["tool_calls"] = [{"id": f"c{i}{j}", "type": "function",
                                          "function": {"name": t["name"], "arguments": t.get("arguments")}}
                                         for j, t in enumerate(att["tool_calls"])]
                errors += str(att.get("finish", "")).startswith("error")
                key = CachedClient.make_key(client.model_id, client.params, messages, [tool])
                out.append({"key": key, "n": seen[key], "msg": msg, "usage": att.get("usage") or {}, "finish": att.get("finish")})
                seen[key] += 1
                # the next attempt's request, exactly as Society.call builds it
                messages = messages + [{"role": "assistant", "content": (att.get("content") or "") or "(no action)"},
                                       {"role": "user", "content": f"Stay in character and call {tool['function']['name']} now."}]
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text("".join(json.dumps(o, ensure_ascii=False) + "\n" for o in out), encoding="utf-8")
    print(f"{len(out)} answers from {src} -> {dest} ({errors} were API errors, kept so the replay is exact)")


if __name__ == "__main__":
    rebuild(sys.argv[1], sys.argv[2])
