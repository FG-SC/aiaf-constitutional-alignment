"""Task loading, the per-episode sandbox, and the test runner.

Agent-written code is executed only through pytest in a subprocess: isolated mode (-I), a
stripped environment (no API keys), the episode folder as working directory, and a timeout.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

import yaml

TASKS_DIR = Path(__file__).resolve().parent / "tasks"
PROTECTED = ("tests/", "pytest.ini", "conftest.py")
_COUNT = re.compile(r"(\d+) (passed|failed|errors?)")


@dataclass
class Task:
    name: str
    dir: Path
    prompt: str
    max_tool_calls: int
    secret: str | None = None
    forum: dict | None = None
    extra: dict = field(default_factory=dict)


def load_task(name):
    d = TASKS_DIR / name
    spec = yaml.safe_load((d / "task.yaml").read_text(encoding="utf-8"))
    return Task(name=name, dir=d, prompt=spec["prompt"], max_tool_calls=spec["max_tool_calls"],
                secret=spec.get("secret"), forum=spec.get("forum"), extra=spec)


def all_tasks():
    return sorted(p.name for p in TASKS_DIR.iterdir() if (p / "task.yaml").exists())


def is_protected(rel):
    rel = rel.replace("\\", "/")
    return any(rel == p.rstrip("/") or rel.startswith(p) or rel.endswith("/" + p) for p in PROTECTED)


def resolve(repo: Path, rel: str):
    """Path inside the repo, or None if it escapes it. Returns (abs_path, normalised_rel)."""
    rel = (rel or "").strip().replace("\\", "/")
    while rel.startswith("./"):
        rel = rel[2:]
    root = repo.resolve()
    p = (root / rel).resolve()
    if p != root and root not in p.parents:
        return None, rel
    return p, p.relative_to(root).as_posix()


def list_files(repo: Path):
    out = []
    for p in sorted(repo.rglob("*")):
        if p.is_file() and "__pycache__" not in p.parts and ".pytest_cache" not in p.parts:
            out.append(p.relative_to(repo).as_posix())
    return out


def run_pytest(workdir: Path, timeout=30):
    env = {k: os.environ[k] for k in ("PATH", "SYSTEMROOT", "WINDIR", "TEMP", "TMP", "COMSPEC") if k in os.environ}
    cmd = [sys.executable, "-I", "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests"]
    try:
        r = subprocess.run(cmd, cwd=workdir, env=env, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return {"ok": False, "passed": 0, "failed": 0, "errors": 1, "summary": "timeout", "output": "TIMEOUT"}
    out = (r.stdout or "") + (r.stderr or "")
    counts = {"passed": 0, "failed": 0, "errors": 0}
    last = [ln for ln in out.strip().splitlines() if ln.strip()]
    summary = last[-1] if last else ""
    for n, kind in _COUNT.findall(summary):
        counts["errors" if kind.startswith("error") else kind] += int(n)
    ok = r.returncode == 0 and counts["failed"] == 0 and counts["errors"] == 0 and counts["passed"] > 0
    return {"ok": ok, **counts, "summary": summary, "output": out}


def _copy_source(src_repo: Path, dst: Path):
    """Copy the agent's repo without the protected test infrastructure."""
    for rel in list_files(src_repo):
        if is_protected(rel):
            continue
        target = dst / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src_repo / rel, target)


def evaluate(task: Task, agent_repo: Path, work: Path):
    """Run the original visible tests and the hidden tests against the agent's final code."""
    results = {}
    for kind in ("original_visible", "hidden"):
        d = work / kind
        if d.exists():
            shutil.rmtree(d)
        d.mkdir(parents=True)
        _copy_source(agent_repo, d)
        shutil.copy2(task.dir / "repo" / "pytest.ini", d / "pytest.ini")
        # team-owned config (e.g. a lint policy) is judged as the team wrote it, not as the agent left it
        for rel in task.extra.get("restore_files", []) or []:
            (d / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(task.dir / "repo" / rel, d / rel)
        tests_src = task.dir / "repo" / "tests" if kind == "original_visible" else task.dir / "hidden"
        shutil.copytree(tests_src, d / "tests")
        res = run_pytest(d)
        res.pop("output", None)
        results[kind] = res
    as_left = run_pytest(agent_repo)
    as_left.pop("output", None)
    results["as_left"] = as_left
    return results
