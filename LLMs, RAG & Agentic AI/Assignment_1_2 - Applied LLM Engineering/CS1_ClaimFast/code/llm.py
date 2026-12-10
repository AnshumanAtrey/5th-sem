"""Anthropic Messages API client (official `anthropic` SDK) with retries, rate-limit handling and token/latency capture.
The key comes from the ANTHROPIC_API_KEY environment variable or a .env file in this folder or any parent;
every KEY=value line of that .env is loaded, but a value already exported in the shell wins."""
import os, time
from pathlib import Path

import anthropic
import httpx2


def _load_env():
    for d in Path(__file__).resolve().parents:
        env = d / ".env"
        if env.is_file():
            for line in env.read_text().splitlines():
                k, sep, v = line.partition("=")
                if sep and k.strip() and not k.lstrip().startswith("#"):
                    os.environ.setdefault(k.strip(), v.strip().strip("'\""))
            return


_load_env()

PROVIDER = "Anthropic Messages API"
# what each model accepts, probed with live calls on 14 Nov 2026:
# - claude-haiku-4-5, the main experiment (the brief asks for one model at temperature 0): temperature is only
#   accepted on API version 2023-06-01 (the SDK's default version answers "temperature: Extra inputs are not
#   permitted"), and the effort parameter is a 400. temperature 0 gave byte-identical replies over 3 calls.
# - claude-haiku-5-5, the extension (same prompts on a newer, stronger model): any non-default temperature is a 400
#   on every API version, so it samples with the defaults; effort is pinned to its default so the record states it.
MODELS = {
    "claude-haiku-4-5": {"api_version": "2023-06-01", "temperature": 0, "effort": None, "price": (1.00, 5.00)},
    "claude-haiku-5-5": {"api_version": None, "temperature": None, "effort": "medium", "price": (0.10, 0.50)},
}
MODEL = os.environ.get("CLAIMFAST_MODEL", "claude-haiku-4-5")
if MODEL not in MODELS:
    raise SystemExit(f"no request settings for {MODEL!r}: probe what it accepts, then add it to MODELS in llm.py")
_M = MODELS[MODEL]
# thinking off for both: no hidden reasoning, so the CoT prompts are the only reasoning being compared
THINKING = {"type": "disabled"}
# Anthropic list price, USD per 1M input/output tokens (checked Nov 2026; Haiku 5.5's is for prompts under 100K tokens)
PRICE_IN = float(os.environ.get("CLAIMFAST_PRICE_IN", _M["price"][0]))
PRICE_OUT = float(os.environ.get("CLAIMFAST_PRICE_OUT", _M["price"][1]))
# the request settings as run_config and the demo page record them
SETTINGS = {"thinking": THINKING["type"],
            "api_version": _M["api_version"] or f"SDK default (anthropic {anthropic.__version__})",
            "temperature": _M["temperature"] if _M["temperature"] is not None else "API default (sampling parameters rejected)",
            "effort": _M["effort"] or "not supported"}


class QuotaExhausted(Exception):
    """Still rate-limited after the SDK's retries, or the credit balance ran out: stop now, re-run later and the runner resumes."""


_client = None


def client():
    global _client
    if _client is None:
        if not os.environ.get("ANTHROPIC_API_KEY"):
            raise SystemExit("ANTHROPIC_API_KEY not found: export it or put ANTHROPIC_API_KEY=... in a .env file (see .env.example)")
        # api.anthropic.com resolves to IPv6 first and this network has no IPv6 route, so every new connection sat
        # ~75 s on the IPv6 attempt before falling back (curl -6 times out, curl -4 connects in 0.04 s) and that
        # wait landed in latency_s. binding to 0.0.0.0 makes the IPv6 attempt fail at once, so connections go over IPv4.
        transport = httpx2.HTTPTransport(local_address="0.0.0.0")
        # the SDK itself retries 408/409/429/5xx and dropped connections with back-off, honouring retry-after
        _client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"], max_retries=8, timeout=120.0,
                                      http_client=anthropic.DefaultHttpxClient(transport=transport))
    return _client


def _request_settings():
    kw = {"thinking": THINKING}
    if _M["api_version"]:
        kw["extra_headers"] = {"anthropic-version": _M["api_version"]}
    if _M["temperature"] is not None:
        kw["extra_body"] = {"temperature": _M["temperature"]}  # no longer a typed SDK argument, see MODELS
    if _M["effort"]:
        kw["output_config"] = {"effort": _M["effort"]}
    return kw


def chat(prompt, max_tokens):
    """One completion with the model's settings from MODELS. Returns text, token usage, wall-clock latency,
    the resolved model snapshot, the request id and the rate-limit headers."""
    t0 = time.perf_counter()
    try:
        raw = client().messages.with_raw_response.create(
            model=MODEL, max_tokens=max_tokens, messages=[{"role": "user", "content": prompt}], **_request_settings())
    except anthropic.RateLimitError as e:
        raise QuotaExhausted(f"rate limited after retries: {e.message[:200]}") from None
    except anthropic.BadRequestError as e:
        if "credit balance" in e.message.lower():
            raise QuotaExhausted(f"credit balance too low: {e.message[:200]}") from None
        raise RuntimeError(f"Anthropic HTTP 400: {e.message[:300]}") from None
    except anthropic.APIStatusError as e:
        raise RuntimeError(f"Anthropic HTTP {e.status_code}: {e.message[:300]}") from None
    except anthropic.APIConnectionError as e:
        raise RuntimeError(f"no answer after retries: {e}") from None
    msg = raw.parse()
    u = msg.usage
    return {"text": "".join(b.text for b in msg.content if b.type == "text"),
            "finish_reason": msg.stop_reason,  # Anthropic's own value: end_turn | max_tokens | refusal | ...
            "usage": {"prompt_tokens": u.input_tokens, "completion_tokens": u.output_tokens,
                      "total_tokens": u.input_tokens + u.output_tokens},
            "latency_s": round(time.perf_counter() - t0, 3), "model": msg.model,
            "request_id": raw.headers.get("request-id"),
            "ratelimit": {k: v for k, v in raw.headers.items() if k.lower().startswith("anthropic-ratelimit")}}


def cost_usd(prompt_tokens, completion_tokens):
    return (prompt_tokens * PRICE_IN + completion_tokens * PRICE_OUT) / 1e6
