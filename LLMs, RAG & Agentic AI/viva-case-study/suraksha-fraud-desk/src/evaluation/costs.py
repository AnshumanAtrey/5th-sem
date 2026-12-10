"""Money and speed: LLM cost from real token counts, rupees per million messages, monthly bill, p95 latency."""
import numpy as np

from config.settings import CACHE_WRITE_MULT, LLM_MODELS, MONTHLY_MESSAGES, USD_INR


def llm_cost_usd(input_tokens, output_tokens, model, cache_write_tokens=0, cache_read_tokens=0):
    m = LLM_MODELS[model]
    return (input_tokens * m["price_in"] + cache_write_tokens * m["price_in"] * CACHE_WRITE_MULT
            + cache_read_tokens * m["price_cache_read"] + output_tokens * m["price_out"]) / 1e6


def per_million_inr(cost_usd_per_message):
    return cost_usd_per_message * 1e6 * USD_INR


def monthly_inr(per_million):
    return per_million * MONTHLY_MESSAGES / 1e6


def p95_ms(latencies_s):
    return float(np.percentile(np.asarray(latencies_s, dtype=float), 95) * 1000)


def llm_usage_summary(df, model):
    """df = one LLM run (one row per message with input/output tokens and latency)."""
    ok = df[df["error"].isna()]
    cw = ok["cache_write_tokens"].sum() if "cache_write_tokens" in ok else 0
    cr = ok["cache_read_tokens"].sum() if "cache_read_tokens" in ok else 0
    usd = llm_cost_usd(ok["input_tokens"].sum(), ok["output_tokens"].sum(), model, cw, cr)
    per_msg = usd / len(ok) if len(ok) else float("nan")
    pm = per_million_inr(per_msg)
    return {"calls": len(df), "errors": int(df["error"].notna().sum()),
            "input_tokens": int(ok["input_tokens"].sum()), "cache_read_tokens": int(cr), "cache_write_tokens": int(cw),
            "output_tokens": int(ok["output_tokens"].sum()),
            "avg_output_tokens": float(ok["output_tokens"].mean()),
            "spent_usd": usd, "inr_per_million": pm, "inr_per_month": monthly_inr(pm),
            "p50_ms": float(np.percentile(ok["latency_s"], 50) * 1000), "p95_ms": p95_ms(ok["latency_s"])}
