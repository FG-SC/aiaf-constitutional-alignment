"""Offline checks of the API clients: requests.post is replaced by scripted answers, no network.

    .venv\\Scripts\\python.exe pilot\\selftest_client.py
"""
import json
import os
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
os.environ.setdefault("OPENROUTER_API_KEY", "test-not-a-key")
os.environ.setdefault("GROQ_API_KEY", "test-not-a-key")

import groq_client  # noqa: E402
from groq_client import GroqClient, OpenRouterClient, QuotaExhausted, make_client  # noqa: E402

FAILS = []


def check(name, ok):
    print(("PASS " if ok else "FAIL ") + name)
    if not ok:
        FAILS.append(name)


class Resp:
    def __init__(self, status, body, headers=None):
        self.status_code, self._body, self.headers = status, body, headers or {}
        self.text = json.dumps(body)

    def json(self):
        return self._body


def script(*answers):
    sent = []
    answers = list(answers)

    def post(url, json=None, timeout=None, headers=None):
        sent.append({"url": url, "payload": json})
        return answers.pop(0)
    groq_client.requests.post = post
    groq_client.time.sleep = lambda s: None
    return sent


OK = {"choices": [{"message": {"role": "assistant", "content": "hi", "reasoning": "r"}, "finish_reason": "stop"}],
      "usage": {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15, "cost": 0.0012},
      "provider": "Groq"}

cfg = yaml.safe_load((HERE / "config.yaml").read_text(encoding="utf-8"))
import tempfile  # noqa: E402
_TMP = tempfile.TemporaryDirectory()
cfg["openrouter"]["budget_ledger"] = str(Path(_TMP.name) / "test_spend.json")  # never touch the real ledger

# 1. config default and translation of Groq-style params
c = make_client(cfg, "gpt-oss-20b")
check("config api defaults to openrouter", isinstance(c, OpenRouterClient))
sent = script(Resp(200, OK))
msg, usage, finish = c.chat([{"role": "user", "content": "x"}], tools=[{"type": "function", "function": {"name": "f"}}])
p = sent[0]["payload"]
check("posts to OpenRouter", sent[0]["url"] == groq_client.OPENROUTER_URL)
check("model id unchanged", p["model"] == "openai/gpt-oss-20b")
check("reasoning_effort -> reasoning.effort", p.get("reasoning") == {"effort": "low"} and "reasoning_effort" not in p)
check("max_completion_tokens -> max_tokens", p.get("max_tokens") == 1500 and "max_completion_tokens" not in p)
check("provider pinned to groq, no fallbacks", p.get("provider") == {"order": ["groq"], "allow_fallbacks": False})
check("tools passed", p.get("tool_choice") == "auto" and len(p["tools"]) == 1)
check("reply, reasoning and provider returned", msg["content"] == "hi" and msg["reasoning"] == "r" and usage["provider"] == "Groq")
check("tokens and cost recorded", c.tokens_used == 15 and abs(c.cost_used - 0.0012) < 1e-9)

# 2. meta-agent extra params are translated too; qwen drops reasoning_format and uses its own provider
m = make_client(cfg, "gpt-oss-120b", extra={"max_completion_tokens": 2500})
check("meta extra max tokens translated", m.params.get("max_tokens") == 2500)
q = make_client(cfg, "qwen3.8-27b")
check("qwen: reasoning_format dropped, own provider",
      "reasoning_format" not in q.params and q.params["provider"]["order"] == ["deepinfra"])

# 3. out of credits stops the run (resumable), like Groq's daily quota
script(Resp(402, {"error": {"code": 402, "message": "Insufficient credits"}}))
try:
    c.chat([{"role": "user", "content": "x"}])
    check("402 raises QuotaExhausted", False)
except QuotaExhausted:
    check("402 raises QuotaExhausted", True)

# 4. 429 and 200-with-error are retried
sent = script(Resp(429, {"error": {"message": "rate limited"}}),
              Resp(200, {"choices": [{"error": {"message": "provider error"}, "finish_reason": "error"}]}),
              Resp(200, OK))
msg, _, _ = c.chat([{"role": "user", "content": "x"}])
check("429 and 200-with-error retried, then answered", len(sent) == 3 and msg["content"] == "hi")

# 5. a malformed tool call wrapped by OpenRouter comes back as a message, as on Groq
raw = json.dumps({"error": {"code": "tool_use_failed", "failed_generation": "{bad json"}})
script(Resp(400, {"error": {"code": 400, "message": "Provider returned error", "metadata": {"raw": raw, "provider_name": "Groq"}}}))
msg, _, finish = c.chat([{"role": "user", "content": "x"}], tools=[{"type": "function", "function": {"name": "f"}}])
check("wrapped tool_use_failed -> message with the broken output", finish == "tool_use_failed" and msg["content"] == "{bad json")

# 6. Groq still works when chosen
g = make_client(cfg, "gpt-oss-20b", api="groq")
sent = script(Resp(200, OK))
g.chat([{"role": "user", "content": "x"}])
check("--api groq posts to Groq with Groq params", isinstance(g, GroqClient) and not isinstance(g, OpenRouterClient)
      and sent[0]["url"] == groq_client.URL and sent[0]["payload"].get("reasoning_effort") == "low")

# 7. the dollar cap: shared ledger across clients, refuses calls once reached
import tempfile  # noqa: E402
from groq_client import Budget  # noqa: E402
with tempfile.TemporaryDirectory() as tmp:
    b = Budget(0.002, Path(tmp) / "spend.json")
    c1 = OpenRouterClient("openai/gpt-oss-20b", {}, budget=b)
    c2 = OpenRouterClient("openai/gpt-oss-120b", {}, budget=b)
    script(Resp(200, OK), Resp(200, OK), Resp(200, OK))
    c1.chat([{"role": "user", "content": "x"}])          # $0.0012
    check("ledger records the cost", abs(b.spent() - 0.0012) < 1e-9)
    c2.chat([{"role": "user", "content": "x"}])          # $0.0024 total: over the cap, but it was under before the call
    try:
        c1.chat([{"role": "user", "content": "x"}])
        check("cap refuses the next call, across clients", False)
    except QuotaExhausted as e:
        check("cap refuses the next call, across clients", "budget cap" in str(e))
    b2 = Budget(0.002, Path(tmp) / "spend.json")          # a new process reads the same ledger
    check("cap survives a restart", b2.spent() >= 0.0024 - 1e-9)
with tempfile.TemporaryDirectory() as tmp:
    g, r = Budget(1.0, Path(tmp) / "global.json"), Budget(0.001, Path(tmp) / "run.json")
    c3 = OpenRouterClient("openai/gpt-oss-20b", {}, budget=[g, r])
    script(Resp(200, OK), Resp(200, OK))
    c3.chat([{"role": "user", "content": "x"}])
    try:
        c3.chat([{"role": "user", "content": "x"}])
        check("a per-run cap stops the run while the global one still has room", False)
    except QuotaExhausted:
        check("a per-run cap stops the run while the global one still has room", g.spent() > 0 and r.spent() > 0)
# 8. replay cache: a rerun gets the saved answers without calling the API, in the same order
from groq_client import CachedClient  # noqa: E402
with tempfile.TemporaryDirectory() as tmp:
    sent = script(Resp(200, OK), Resp(200, OK))
    first = CachedClient(OpenRouterClient("openai/gpt-oss-20b", {}), Path(tmp) / "cache.jsonl")
    m = [{"role": "user", "content": "same"}]
    first.chat(m)
    first.chat(m)                                         # identical request again: its own cache entry
    sent_after_first = len(sent)
    again = CachedClient(OpenRouterClient("openai/gpt-oss-20b", {}), Path(tmp) / "cache.jsonl")
    r1, u1, _ = again.chat(m)
    r2, u2, _ = again.chat(m)
    check("rerun replays both answers with no API call", len(sent) == sent_after_first == 2 and again.hits == 2
          and again.misses == 0 and u1.get("cached") and again.cost_used == 0)
    script(Resp(200, OK))
    again.chat(m)                                         # a third identical request is new: it is paid
    check("a request past the cache goes to the API", again.misses == 1)
cfg_cap = make_client(cfg, "gpt-oss-20b").budget
check("config sets a $20 cap", cfg_cap is not None and cfg_cap.cap == 20.0)

print("ALL PASS" if not FAILS else f"{len(FAILS)} FAILED")
sys.exit(1 if FAILS else 0)
