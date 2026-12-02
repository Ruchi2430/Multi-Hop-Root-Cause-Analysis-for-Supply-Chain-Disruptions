"""Language model client with retry, token accounting and strict JSON parsing.

Provider-agnostic by design. The study uses Groq, but the frontier-reference
run described in the limitations chapter needs a second provider, so both are
supported behind one interface.

Every call records prompt and completion tokens so efficiency can be reported
per condition and the token budget tracked against the tier plan.
"""
from __future__ import annotations

import json
import os
import re
import time
from dataclasses import dataclass, field

from dotenv import load_dotenv

load_dotenv()


@dataclass
class LLMResult:
    ok: bool
    data: dict = field(default_factory=dict)
    raw: str = ""
    prompt_tokens: int = 0
    completion_tokens: int = 0
    latency_s: float = 0.0
    attempts: int = 1
    error: str | None = None

    @property
    def total_tokens(self) -> int:
        return self.prompt_tokens + self.completion_tokens


def _extract_json(text: str) -> dict:
    """Pull the first JSON object out of a response, tolerating code fences.

    Open-weight models wrap JSON in prose or fences more often than frontier
    models do, so this is deliberately forgiving. A response that genuinely
    contains no object still raises, and is recorded as an error rather than
    silently dropped.
    """
    t = (text or "").strip()
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", t, flags=re.S)
    try:
        return json.loads(t)
    except json.JSONDecodeError:
        pass
    depth, start = 0, None
    for i, ch in enumerate(t):
        if ch == "{":
            if depth == 0:
                start = i
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0 and start is not None:
                try:
                    return json.loads(t[start:i + 1])
                except json.JSONDecodeError:
                    start = None
    raise ValueError("no JSON object found in response")


# Groq states the exact wait in the 429 body, e.g. "Please try again in
# 20.115s". On the free tier the per-minute ceiling is 8,000 tokens, so a
# single case can need a 20-30 s pause -- far longer than exponential backoff
# from a 2 s base ever waits.
_RETRY_AFTER = re.compile(r"try again in ([\d.]+)\s*s", re.I)


class KeyInvalid(RuntimeError):
    """The key itself is rejected -- 401, invalid or expired.

    Distinct from QuotaExhausted because it never recovers: waiting does not
    help and neither does another case. Raised so the caller drops the key
    immediately rather than recording one failed row per remaining case, which
    is how twelve expired keys silently produced 36 failures that looked like
    model errors.
    """


class QuotaExhausted(RuntimeError):
    """Daily token allowance is gone. Unlike a per-minute limit this will not
    clear within a run, so retrying it only burns wall clock and produces
    nothing. Raised so the caller can stop cleanly instead of filling the
    result file with failures."""


class LLMClient:
    """Thin wrapper over a provider SDK. Model version is pinned by config."""

    def __init__(self, cfg: dict):
        self.provider = cfg.get("provider", "groq").lower()
        self.model = cfg["model"]
        # An explicit key allows one client per shard when work is split
        # across several keys; otherwise the environment supplies it.
        self.api_key = cfg.get("api_key")
        self.temperature = cfg.get("temperature", 0.0)
        self.max_tokens = cfg.get("max_tokens", 1500)
        self.json_mode = cfg.get("json_mode", True)
        self.reasoning_effort = cfg.get("reasoning_effort")
        r = cfg.get("retry", {})
        self.attempts = r.get("attempts", 4)
        self.backoff = r.get("backoff_base_s", 2)
        # A per-minute throttle is not a failure, so it gets its own budget
        # rather than consuming the retries reserved for real errors.
        self.rate_limit_retries = r.get("rate_limit_retries", 8)
        self.max_rate_wait_s = r.get("max_rate_wait_s", 90)
        self._client = None
        self._json_mode_supported = self.json_mode

    # ------------------------------------------------------------ providers
    def _lazy(self):
        if self._client is not None:
            return self._client
        if self.provider == "groq":
            from groq import Groq
            key = self.api_key or os.environ.get("GROQ_API_KEY")
            if not key:
                raise RuntimeError(
                    "GROQ_API_KEY is not set. Copy .env.example to .env and add "
                    "the key, or run a deterministic condition (EXP-00, EXP-03, "
                    "EXP-04) which needs no model.")
            self._client = Groq(api_key=key)
        elif self.provider == "anthropic":
            import anthropic
            key = self.api_key or os.environ.get("ANTHROPIC_API_KEY")
            if not key:
                raise RuntimeError("ANTHROPIC_API_KEY is not set.")
            self._client = anthropic.Anthropic(api_key=key)
        else:
            raise ValueError(f"unknown provider: {self.provider}")
        return self._client

    def _call_groq(self, system: str, user: str, seed=None):
        kw = dict(
            model=self.model,
            messages=[{"role": "system", "content": system},
                      {"role": "user", "content": user}],
            temperature=self.temperature,
            max_tokens=self.max_tokens,
        )
        if self.reasoning_effort:
            kw["reasoning_effort"] = self.reasoning_effort
        if seed is not None:
            # Without this the seed never reaches the provider and the three
            # runs measure API noise rather than a controlled replication.
            kw["seed"] = int(seed)
        if self._json_mode_supported:
            kw["response_format"] = {"type": "json_object"}

        try:
            resp = self._lazy().chat.completions.create(**kw)
        except Exception as exc:                                # noqa: BLE001
            msg = str(exc)
            # Some models reject structured-output mode outright. Disable it
            # once for the remainder of the run rather than failing every call.
            if self._json_mode_supported and "response_format" in msg.lower():
                self._json_mode_supported = False
                kw.pop("response_format", None)
                resp = self._lazy().chat.completions.create(**kw)
            elif "json_validate_failed" in msg or "Failed to validate JSON" in msg:
                # Groq validated the model's own output server side and
                # rejected it, returning an empty generation. This is a hard
                # 400: it recurs identically on every retry, so a case hitting
                # it is permanently unanswerable while the mode stays on.
                # gpt-oss spends part of its budget on reasoning tokens, and
                # when the JSON is left unclosed the server discards the whole
                # response rather than returning the partial text.
                #
                # Dropping structured output for THIS call only is the right
                # remedy: _extract_json already tolerates fences and prose, so
                # nothing downstream depends on the mode, and other cases keep
                # the reliability it provides.
                kw.pop("response_format", None)
                resp = self._lazy().chat.completions.create(**kw)
            else:
                raise
        return (resp.choices[0].message.content or "",
                resp.usage.prompt_tokens, resp.usage.completion_tokens)

    def _call_anthropic(self, system: str, user: str, seed=None):
        msg = self._lazy().messages.create(
            model=self.model, max_tokens=self.max_tokens,
            temperature=self.temperature, system=system,
            messages=[{"role": "user", "content": user}])
        return ("".join(b.text for b in msg.content if b.type == "text"),
                msg.usage.input_tokens, msg.usage.output_tokens)

    # ------------------------------------------------------------ interface
    def complete(self, system: str, user: str,
                 seed: int | None = None) -> LLMResult:
        t0 = time.time()
        last = None
        attempt = 0
        throttled = 0
        while True:
            attempt += 1
            try:
                caller = (self._call_groq if self.provider == "groq"
                          else self._call_anthropic)
                raw, pt, ct = caller(system, user, seed)
                return LLMResult(ok=True, data=_extract_json(raw), raw=raw,
                                 prompt_tokens=pt, completion_tokens=ct,
                                 latency_s=time.time() - t0, attempts=attempt)
            except Exception as exc:                            # noqa: BLE001
                msg = str(exc)
                if ("invalid_api_key" in msg or "expired_api_key" in msg
                        or "Invalid API Key" in msg):
                    raise KeyInvalid(msg[:200]) from exc
                if "tokens per day" in msg or "TPD" in msg:
                    raise QuotaExhausted(msg[:200]) from exc
                last = exc
                hint = _RETRY_AFTER.search(msg)
                if hint and throttled < self.rate_limit_retries:
                    # Wait as long as the provider says the window needs.
                    # Retrying sooner cannot succeed, and each premature call
                    # would otherwise spend one of the error retries.
                    throttled += 1
                    attempt -= 1
                    time.sleep(min(float(hint.group(1)) + 1.0,
                                   self.max_rate_wait_s))
                    continue
                if attempt >= self.attempts:
                    break
                time.sleep(self.backoff ** attempt)
        return LLMResult(ok=False, latency_s=time.time() - t0,
                         attempts=self.attempts,
                         error=f"{type(last).__name__}: {last}")
