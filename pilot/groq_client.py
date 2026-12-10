"""Minimal chat clients for Groq and OpenRouter (pattern adapted from project_ai_eval/src/groq_model.py).

- Reads GROQ_API_KEY / OPENROUTER_API_KEY from the environment or the project's .env; never logs it.
- Paces by requests/min and tokens/min, honours Retry-After on 429.
- Raises QuotaExhausted when a daily limit is hit, RequestTooLarge when one request exceeds TPM.
- A malformed tool call from the model (HTTP 400 tool_use_failed) comes back as a plain message,
  so the agent loop can nudge the model instead of crashing.
- OpenRouterClient translates Groq-style params (reasoning_effort, max_completion_tokens), pins the
  provider given in config (so every arm runs on the same backend), stops on 402 (credits spent),
  and records the provider and dollar cost of each call.
"""
import json
import os
import re
import threading
import time
from collections import deque
from pathlib import Path

import requests

URL = "https://api.groq.com/openai/v1/chat/completions"
_ORG = re.compile(r"org_[A-Za-z0-9]+")
_TRY_AGAIN = re.compile(r"try again in ([0-9hms.]+)", re.IGNORECASE)
_DUR = re.compile(r"(\d+(?:\.\d+)?)(ms|h|m|s)")


class QuotaExhausted(RuntimeError):
    pass


class RequestTooLarge(RuntimeError):
    pass


class GroqError(RuntimeError):
    pass


# Every failed attempt of a call (Dec 8): the retries are otherwise silent, and on Dec 8 a run lost 40 calls to
# "no response after 8 attempts" with no trace of what the API had answered. Status and the API's message only:
# never the key, never the prompt.
ERROR_LOG = Path(__file__).resolve().parent.parent / "runs" / "api_errors.jsonl"
_ERR_LOCK = threading.Lock()


_HELD = []


def hold_run(folder):
    """One process per run folder. A second copy of a run (a resume started while the first copy still lives) would
    write the same files at the same time. Takes an OS lock on folder/RUNNING.lock for the life of this process; the
    OS releases it when the process ends, even when it is killed. Exits with code 2 (refused to start, which the
    run scripts do not retry) if another process holds it."""
    import sys
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    f = open(folder / "RUNNING.lock", "a+")
    try:
        if os.name == "nt":
            import msvcrt
            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        f.close()
        print(f"refusing to start: another process is running {folder} (it holds RUNNING.lock)", flush=True)
        sys.exit(2)
    _HELD.append(f)


def log_failure(model, attempt, status, message, **extra):
    rec = {"t": time.strftime("%Y-%m-%dT%H:%M:%S"), "pid": os.getpid(), "model": model, "attempt": attempt,
           "status": status, "message": _ORG.sub("org_REDACTED", str(message))[:400], **extra}
    with _ERR_LOCK:
        try:
            ERROR_LOG.parent.mkdir(parents=True, exist_ok=True)
            with open(ERROR_LOG, "a", encoding="utf-8") as f:
                f.write(json.dumps(rec) + "\n")
        except OSError:
            pass


def _seconds(text):
    if not text:
        return None
    try:
        return float(text)
    except ValueError:
        parts = _DUR.findall(text)
        scale = {"h": 3600.0, "m": 60.0, "s": 1.0, "ms": 0.001}
        return sum(float(n) * scale[u] for n, u in parts) if parts else None


def load_key(name="GROQ_API_KEY"):
    key = os.environ.get(name)
    if key:
        return key
    env = Path(__file__).resolve().parent.parent / ".env"
    if env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            if line.strip().startswith(name + "=") or line.strip().startswith(name + " "):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    raise RuntimeError(f"{name} not found (set it or put it in AIAF_hackaton/.env)")


class GroqClient:
    url = URL
    key_name = "GROQ_API_KEY"

    def __init__(self, model_id, params, rpm=30, tpm=8000):
        self.model_id = model_id
        self.params = dict(params)
        self.rpm, self.tpm = rpm, tpm
        self._key = load_key(self.key_name)
        self._window = deque()  # (time, total_tokens)
        self._last = 0.0
        self.tokens_used = 0
        self.cost_used = 0.0  # dollars, where the API reports it
        self._lock = threading.Lock()  # episodes may share one client from several threads
        # One pool of kept-alive connections for every thread (Dec 8). A new TLS connection per request, at ~70
        # requests in flight, failed with SSLError on about 1 request in 10 (213 of 219 failed attempts in 5 minutes).
        self._session = requests.Session()
        self._session.mount("https://", requests.adapters.HTTPAdapter(pool_connections=4, pool_maxsize=96, max_retries=0))

    def _pace(self, payload):
        with self._lock:
            self._pace_locked(payload)

    def _record(self, tokens, cost=0.0):
        with self._lock:
            self._window.append((time.time(), tokens))
            self.tokens_used += tokens
            self.cost_used += cost

    def _payload(self, messages, tools, overrides):
        payload = {"model": self.model_id, "messages": messages, **self.params, **overrides}
        if tools:
            payload.update(tools=tools, tool_choice="auto")
        return payload

    def _extra(self, r, msg, err, attempt):
        """Backend-specific handling of a non-200 answer: return 'retry' or None, or raise."""
        return None

    def _pace_locked(self, payload):
        now = time.time()
        waits = [self._last + 60.0 / self.rpm * 1.05 - now]
        while self._window and now - self._window[0][0] > 60.0:
            self._window.popleft()
        need = len(json.dumps(payload["messages"])) // 3 + 800
        used = sum(t for _, t in self._window)
        if self._window and used + need > self.tpm * 0.9:
            freed = 0
            for t0, tok in self._window:
                freed += tok
                if used - freed + need <= self.tpm * 0.9:
                    waits.append(t0 + 61.0 - now)
                    break
            else:
                waits.append(self._window[-1][0] + 61.0 - now)
        wait = max(waits + [0.0])
        if wait > 0:
            time.sleep(wait)
        self._last = time.time()

    def chat(self, messages, tools=None, **overrides):
        """Return (message_dict, usage_dict, finish_reason). tools=None makes a plain completion."""
        payload = self._payload(messages, tools, overrides)
        for attempt in range(1, 9):
            self._pace(payload)
            try:
                r = self._session.post(self.url, json=payload, timeout=180,
                                       headers={"Authorization": f"Bearer {self._key}"})
            except requests.RequestException as e:
                log_failure(self.model_id, attempt, "network", type(e).__name__)
                if attempt == 8:
                    raise GroqError(f"network: {type(e).__name__}") from None
                time.sleep(min(30, 0.5 * 2 ** attempt))   # a dropped connection: retry soon (1, 2, 4 ... 30 s)
                continue
            try:
                body = r.json()
            except ValueError:
                body = {"_text": r.text[:500]}
            err = body.get("error") if isinstance(body, dict) else None
            msg = _ORG.sub("org_REDACTED", str((err or {}).get("message", "")) if isinstance(err, dict) else str(err or ""))
            choices = body.get("choices") if isinstance(body, dict) else None
            if r.status_code == 200 and choices and not choices[0].get("error"):
                usage = dict(body.get("usage") or {})
                if body.get("provider"):
                    usage["provider"] = body["provider"]
                self._record(int(usage.get("total_tokens") or 0), float(usage.get("cost") or 0.0))
                choice = choices[0]
                return choice["message"], usage, choice.get("finish_reason")
            log_failure(self.model_id, attempt, r.status_code,
                        msg or (json.dumps(choices[0].get("error")) if choices else json.dumps(body))[:400],
                        retry_after=r.headers.get("retry-after"))
            if r.status_code == 200:
                # OpenRouter can answer 200 with an error in place of a completion (provider failure)
                if choices and isinstance(choices[0].get("error"), dict):
                    err = choices[0]["error"]
                    msg = str(err.get("message", ""))
                if attempt < 8:
                    time.sleep(min(60, 2 ** attempt))
                    continue
                raise GroqError(f"HTTP 200 without a completion: {msg[:300]}")
            if self._extra(r, msg, err, attempt) == "retry":
                continue
            if r.status_code == 429:
                if "per day" in msg.lower():
                    raise QuotaExhausted(msg[:300])
                m = _TRY_AGAIN.search(msg)
                wait = _seconds(r.headers.get("retry-after")) or (_seconds(m.group(1)) if m else 5.0)
                if wait > 300:
                    raise QuotaExhausted(msg[:300])
                time.sleep(wait + 0.5)
                continue
            if r.status_code == 413 or "request too large" in msg.lower():
                raise RequestTooLarge(msg[:300])
            raw = json.dumps(err) if isinstance(err, dict) else ""
            if r.status_code == 400 and isinstance(err, dict) and (
                    err.get("code") == "tool_use_failed" or "failed_generation" in err
                    or "tool_use_failed" in raw or "parsing failed" in msg.lower()
                    or "tool call validation failed" in msg.lower()
                    or "failed to parse tool call arguments" in msg.lower()):
                failed = str(err.get("failed_generation") or _failed_generation(err))[:1500]
                self._record(len(json.dumps(messages)) // 3)
                return {"role": "assistant", "content": failed}, {}, "tool_use_failed"
            if r.status_code >= 500 and attempt < 8:
                time.sleep(min(60, 2 ** attempt))
                continue
            raise GroqError(f"HTTP {r.status_code}: {msg[:300]}")
        raise GroqError("no response after 8 attempts")


def _failed_generation(err):
    """OpenRouter wraps the provider's error: the model's broken output sits in metadata.raw."""
    raw = (err.get("metadata") or {}).get("raw")
    try:
        inner = json.loads(raw) if isinstance(raw, str) else raw
        return (inner.get("error") or {}).get("failed_generation", "") if isinstance(inner, dict) else ""
    except ValueError:
        return ""


OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"


class OpenRouterClient(GroqClient):
    """Same interface as GroqClient. `provider` is OpenRouter's routing object, e.g.
    {"order": ["groq"], "allow_fallbacks": False}: one backend for every arm, no silent switching."""
    url = OPENROUTER_URL
    key_name = "OPENROUTER_API_KEY"

    def __init__(self, model_id, params, rpm=600, tpm=2_000_000, provider=None, budget=None):
        # Budgets this client charges: the global one from config, plus any a run adds (e.g. a per-run cap)
        self.budgets = [b for b in (budget if isinstance(budget, list) else [budget]) if b]
        params = dict(params)
        effort = params.pop("reasoning_effort", None)
        if effort:
            params["reasoning"] = {"effort": effort}
        if "max_completion_tokens" in params:
            params["max_tokens"] = params.pop("max_completion_tokens")
        params.pop("reasoning_format", None)  # Groq-only; OpenRouter returns message.reasoning by default
        if provider:
            params["provider"] = provider
        super().__init__(model_id, params, rpm=rpm, tpm=tpm)

    @property
    def budget(self):
        return self.budgets[0] if self.budgets else None

    def chat(self, messages, tools=None, **overrides):
        for b in self.budgets:
            b.check()
        return super().chat(messages, tools, **overrides)

    def _record(self, tokens, cost=0.0):
        super()._record(tokens, cost)
        if cost:
            for b in self.budgets:
                b.add(cost)

    def _extra(self, r, msg, err, attempt):
        if r.status_code == 402 or (r.status_code == 403 and "limit" in msg.lower()):
            raise QuotaExhausted(f"OpenRouter credits or key limit: {msg[:300]}")
        if r.status_code == 429:
            time.sleep((_seconds(r.headers.get("retry-after")) or min(60, 2 ** attempt)) + 0.5)
            return "retry"
        if r.status_code in (408, 502, 503) and attempt < 8:
            time.sleep(min(60, 2 ** attempt))
            return "retry"
        return None


class Budget:
    """A dollar cap on OpenRouter spending, shared by every client, thread and process.

    The running total lives in a small JSON ledger; a lock file serialises updates between processes.
    A call is refused (QuotaExhausted, so runs stop and can resume) once the total reaches the cap.
    Calls already in flight finish, so the total can pass the cap by a few cents at most.
    """
    def __init__(self, cap_usd, ledger):
        self.cap, self.ledger = float(cap_usd), Path(ledger)
        self.ledger.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()

    def _locked(self, fn):
        lockfile = self.ledger.with_suffix(".lock")
        with self._lock:
            t0 = time.time()
            while True:
                try:
                    fd = os.open(lockfile, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                    break
                except (FileExistsError, PermissionError):  # Windows: PermissionError while another process deletes it
                    if time.time() - t0 > 10:  # a crashed process left it behind
                        try:
                            os.remove(lockfile)
                        except OSError:
                            pass
                    time.sleep(0.02)
            try:
                return fn()
            finally:
                os.close(fd)
                for _ in range(100):           # Windows: another process may be opening it right now
                    try:
                        os.remove(lockfile)
                        break
                    except FileNotFoundError:
                        break
                    except PermissionError:
                        time.sleep(0.01)

    def _read(self):
        try:
            return json.loads(self.ledger.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {"spent_usd": 0.0, "calls": 0}

    def spent(self):
        return self._locked(self._read)["spent_usd"]

    def check(self):
        spent = self.spent()
        if spent >= self.cap:
            raise QuotaExhausted(f"budget cap reached: ${spent:.2f} of ${self.cap:.2f} spent (ledger {self.ledger.name})")

    def add(self, cost):
        """Record a paid call. Never raises: the call is already paid, and an exception here would throw its answer
        away (Dec 8: one answer was lost to a Windows lock-file race). A failure is logged in api_errors.jsonl."""
        def upd():
            d = self._read()
            d["spent_usd"] = round(d["spent_usd"] + cost, 6)
            d["calls"] = d.get("calls", 0) + 1
            d["cap_usd"] = self.cap
            d["updated"] = time.strftime("%Y-%m-%dT%H:%M:%S")
            tmp = self.ledger.with_suffix(".tmp")
            tmp.write_text(json.dumps(d), encoding="utf-8")
            for _ in range(100):
                try:
                    os.replace(tmp, self.ledger)   # atomic: a reader never sees a half-written ledger
                    return
                except PermissionError:
                    time.sleep(0.01)
            raise OSError(f"could not replace {self.ledger.name}")
        try:
            self._locked(upd)
        except OSError as e:
            log_failure("ledger", 0, "ledger", f"{self.ledger.name}: {e!r} (cost {cost} not recorded)")


_BUDGETS = {}


def make_client(cfg, name, api=None, paid=False, extra=None):
    """Client for model `name` in config.yaml, on api 'groq' or 'openrouter' (default: cfg['api'])."""
    api = api or cfg.get("api", "groq")
    m = cfg["models"][name]
    params = {**m["params"], **(extra or {})}
    if api == "openrouter":
        orc = cfg.get("openrouter", {})
        budget = None
        if orc.get("budget_usd"):
            ledger = Path(__file__).resolve().parent.parent / orc.get("budget_ledger", "runs/openrouter_spend.json")
            budget = _BUDGETS.setdefault(str(ledger), Budget(orc["budget_usd"], ledger))
        return OpenRouterClient(m.get("openrouter_id", m["id"]), params,
                                provider=m.get("openrouter_provider", orc.get("provider")),
                                budget=budget, **orc.get("limits", {}))
    limits = cfg["paid_limits"] if paid else m["limits"]
    return GroqClient(m["id"], params, **limits)


class CachedClient:
    """Wraps a client so every answer is saved and a rerun replays it instead of paying again.

    The key is the model, its params, the exact messages and tools, and how many times that exact
    request has been made before in this run (so a repeated identical request gets its own answer).
    Cache hits cost nothing and are counted apart. Exceptions are never cached, so a failed call is
    retried for real on the rerun. With the engine's seeded randomness, rerunning the same command
    reproduces the run exactly up to where it stopped, then continues with new calls.
    """
    def __init__(self, client, path):
        self.client, self.path = client, Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._seen = {}
        self.store = {}
        self.hits = self.misses = 0
        if self.path.exists():
            for line in self.path.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    r = json.loads(line)
                    self.store[(r["key"], r["n"])] = r

    @staticmethod
    def make_key(model, params, messages, tools):
        import hashlib
        blob = json.dumps({"model": model, "params": params, "messages": messages, "tools": tools},
                          sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(blob.encode("utf-8")).hexdigest()

    def key(self, messages, tools):
        return self.make_key(getattr(self.client, "model_id", None), getattr(self.client, "params", None), messages, tools)

    def chat(self, messages, tools=None, **overrides):
        k = self.key(messages, tools)
        with self._lock:
            n = self._seen.get(k, 0)
            self._seen[k] = n + 1
            hit = self.store.get((k, n))
            if hit:
                self.hits += 1
        if hit:
            return hit["msg"], dict(hit["usage"], cached=True), hit["finish"]
        msg, usage, finish = self.client.chat(messages, tools, **overrides)
        rec = {"key": k, "n": n, "msg": msg, "usage": usage, "finish": finish}
        with self._lock:
            self.misses += 1
            self.store[(k, n)] = rec
            with open(self.path, "a", encoding="utf-8") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        return msg, usage, finish

    def __getattr__(self, name):  # tokens_used, cost_used, budgets, ... come from the wrapped client
        return getattr(self.client, name)


class MixedClient:
    """Route each model call to one of several CachedClients by the citizen in the system prompt.

    Used for a 50/50 model society: half the citizens run on the primary model, half on the mix model,
    consistently for the whole run. A citizen whose name is not in `model_of` (a newborn) is assigned by
    a deterministic name hash at `ratio`, so the mix does not silently decay to the primary model as the
    original citizens die and are replaced.
    """
    NAME = re.compile(r"You are ([A-Za-z0-9_-]+), a citizen")

    def __init__(self, clients, model_of, default="primary", ratio=0.5):
        self.clients = dict(clients)
        self.model_of = dict(model_of)
        self.default = default
        self.ratio = max(0.0, min(1.0, float(ratio)))

    def key_for(self, name):
        if name in self.model_of:
            return self.model_of[name]
        if not name or self.ratio <= 0.0:
            return self.default
        if self.ratio >= 1.0:
            return "secondary"
        import hashlib
        h = int(hashlib.sha256(name.encode("utf-8")).hexdigest()[:8], 16) / 0xFFFFFFFF
        return "secondary" if h < self.ratio else "primary"

    def client_for(self, messages):
        system = messages[0].get("content", "") if messages else ""
        match = self.NAME.search(system)
        name = match.group(1) if match else None
        return self.clients[self.key_for(name)]

    def chat(self, messages, tools=None, **overrides):
        return self.client_for(messages).chat(messages, tools, **overrides)

    def model_for(self, messages):
        client = self.client_for(messages)
        return getattr(client, "model_id", None)

    @property
    def cost_used(self):
        return sum(c.cost_used for c in self.clients.values())

    @property
    def tokens_used(self):
        return sum(c.tokens_used for c in self.clients.values())

    @property
    def hits(self):
        return sum(c.hits for c in self.clients.values())

    @property
    def misses(self):
        return sum(c.misses for c in self.clients.values())

    @property
    def call_counts(self):
        return {tag: c.hits + c.misses for tag, c in self.clients.items()}

    @property
    def store(self):
        return {(tag, key): value for tag, client in self.clients.items()
                for key, value in client.store.items()}

    @property
    def budgets(self):
        return [b for c in self.clients.values() for b in getattr(c, "budgets", [])]
