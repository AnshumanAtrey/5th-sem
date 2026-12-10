"""Machine B from the case: one Claude call per SMS, through the official `anthropic` SDK.

Each call returns the box, a one-line reason (the case's "free-text reason"), token counts and wall-clock latency.
The answer is forced into a JSON schema, so the box is always one of the three labels."""
import json
import os
import time
from pathlib import Path

import anthropic
import httpx

from config.settings import LLM_MAX_TOKENS, LLM_MODELS


class QuotaExhausted(Exception):
    """Still rate-limited after the SDK's retries, or out of credit: stop the run. Re-running resumes."""


def _load_env():
    """KEY=value lines from the nearest .env up the tree (git-ignored); an exported variable wins."""
    for d in Path(__file__).resolve().parents:
        env = d / ".env"
        if env.is_file():
            for line in env.read_text().splitlines():
                k, sep, v = line.partition("=")
                if sep and k.strip() and not k.lstrip().startswith("#"):
                    os.environ.setdefault(k.strip(), v.strip().strip("'\""))
            return


_load_env()
_client = None


def client():
    global _client
    if _client is None:
        if not os.environ.get("ANTHROPIC_API_KEY"):
            raise SystemExit("ANTHROPIC_API_KEY not found: export it or put it in a .env file (see .env.example)")
        # this network has no IPv6 route and api.anthropic.com resolves IPv6 first; binding to 0.0.0.0 forces IPv4
        # so no ~75 s fallback wait lands inside the latency we measure (found in the Assignment_1_2 run)
        transport = httpx.HTTPTransport(local_address="0.0.0.0")
        _client = anthropic.Anthropic(max_retries=8, timeout=120.0,
                                      http_client=anthropic.DefaultHttpxClient(transport=transport))
    return _client


def classify(model, system, user_text, schema):
    settings = LLM_MODELS[model]
    t0 = time.perf_counter()
    try:
        raw = client().messages.with_raw_response.create(
            model=model, max_tokens=LLM_MAX_TOKENS,
            system=[{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
            messages=[{"role": "user", "content": user_text}],
            output_config={"effort": settings["effort"], "format": {"type": "json_schema", "schema": schema}})
    except anthropic.RateLimitError as e:
        raise QuotaExhausted(f"rate limited after retries: {e.message[:200]}") from None
    except anthropic.BadRequestError as e:
        if "credit balance" in e.message.lower():
            raise QuotaExhausted(f"credit balance too low: {e.message[:200]}") from None
        raise RuntimeError(f"HTTP 400: {e.message[:300]}") from None
    except anthropic.APIStatusError as e:
        raise RuntimeError(f"HTTP {e.status_code}: {e.message[:300]}") from None
    except anthropic.APIConnectionError as e:
        raise RuntimeError(f"no answer after retries: {e}") from None
    latency = time.perf_counter() - t0
    msg = raw.parse()
    out = {"label": None, "reason": None, "stop_reason": msg.stop_reason, "model_snapshot": msg.model,
           "input_tokens": msg.usage.input_tokens, "output_tokens": msg.usage.output_tokens,
           "cache_write_tokens": msg.usage.cache_creation_input_tokens or 0,
           "cache_read_tokens": msg.usage.cache_read_input_tokens or 0,
           "latency_s": round(latency, 3), "request_id": raw.headers.get("request-id"), "error": None}
    if msg.stop_reason == "refusal":
        out["error"] = "refusal"
        return out
    text = "".join(b.text for b in msg.content if b.type == "text")
    try:
        parsed = json.loads(text)
        out["label"], out["reason"] = parsed["label"], parsed["reason"]
    except (json.JSONDecodeError, KeyError):
        out["error"] = f"unparseable ({msg.stop_reason}): {text[:120]}"
    return out
