"""Write and update runs/societies/<run>/manifest.json for reproducibility.

The manifest records what the run is (command, models, params, seed, starts, conditions), the code and
config it ran against (git commit, hashes), the environment, and at the end the calls, cost and outputs.
The per-call and per-round logs remain the primary record; the manifest makes them self-describing.
"""
import hashlib
import json
import platform
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


def _now():
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def _sha256(path):
    try:
        return hashlib.sha256(Path(path).read_bytes()).hexdigest()
    except OSError:
        return None


def _git(*args):
    try:
        return subprocess.check_output(["git", "-C", str(ROOT), *args], text=True,
                                       stderr=subprocess.DEVNULL).strip()
    except Exception:
        return None


def write_manifest(out, **fields):
    """Create out/manifest.json. Unknown fields are kept; `created` is set once."""
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    manifest = {
        "run": fields.get("run"),
        "created": _now(),
        "command": fields.get("command"),
        "git_commit": _git("rev-parse", "HEAD"),
        "git_dirty": bool(_git("status", "--porcelain")),
        "python": platform.python_version(),
        "platform": platform.platform(),
        "config_sha256": _sha256(ROOT / "pilot" / "config.yaml"),
        "constitution_sha256": _sha256(HERE / "constitution.yaml"),
        "models": fields.get("models", []),
        "model_params": fields.get("model_params", {}),
        "seed": fields.get("seed"),
        "starts": fields.get("starts", []),
        "start_vectors": fields.get("start_vectors", []),
        "epochs": fields.get("epochs"),
        "rounds": fields.get("rounds"),
        "crises": fields.get("crises"),
        "crisis_p": fields.get("crisis_p"),
        "succession": fields.get("succession"),
        "communication": fields.get("communication", "none"),
        "memory_window": fields.get("memory_window", 4),
        "correctors": fields.get("correctors", []),
        "goal": fields.get("goal"),
        "goal_mode": fields.get("goal_mode"),
        "budget_usd": fields.get("budget_usd"),
        "arms": fields.get("arms"),
        "started": _now(),
        "finished": None,
        "epochs_done": 0,
        "calls": None,
        "cost_usd": None,
        "refusals": None,
        "no_valid_answer": None,
        "stopped": None,
        "outputs": fields.get("outputs", [
            "calls.jsonl", "rounds.jsonl", "epochs.jsonl", "successions.jsonl",
            "chronicle.md", "cache.jsonl", "spend.json", "meta.json", "report.md",
            "trajectory.jsonl",
        ]),
        "note": fields.get("note", ""),
    }
    manifest.update({k: v for k, v in fields.items() if k not in manifest})
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
                                       encoding="utf-8")
    return manifest


def update_manifest(out, **fields):
    """Update the existing manifest with the end-of-run fields (calls, cost, finished, ...)."""
    path = Path(out) / "manifest.json"
    try:
        manifest = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        manifest = {"run": Path(out).name}
    manifest.update(fields)
    manifest.setdefault("updated", _now())
    path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return manifest
