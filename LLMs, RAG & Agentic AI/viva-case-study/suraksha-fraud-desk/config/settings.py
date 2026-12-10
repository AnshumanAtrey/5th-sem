"""Every setting the pipeline uses, in one place: paths, labels, models and prices, and the case's business numbers."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_RAW = ROOT / "data" / "raw"
DATA_PROCESSED = ROOT / "data" / "processed"
MODELS_DIR = ROOT / "models"
RESULTS = ROOT / "results"
LLM_RAW = RESULTS / "llm_raw"
TABLES = RESULTS / "tables"
FIGURES = RESULTS / "figures"
PREDICTIONS = RESULTS / "predictions"

# the case's three boxes. this order is used everywhere: tables, prompts, metrics
LABELS = ["phishing", "legitimate", "promotional"]

SEED = 42
TEST_SIZE = 0.20
FEW_SHOT_PER_CLASS = 4

# the LLMs under test. price = USD per 1M tokens, Anthropic list price (cached 3 Nov 2026). The fixed system prompt
# is prompt-cached, as a real deployment would do: cache reads bill at price_cache_read, the first write at 1.25x input.
# both run with adaptive thinking at low effort (Opus 5.5 cannot switch thinking off) and a JSON schema answer.
LLM_MODELS = {
    "claude-haiku-5-5": {"price_in": 0.10, "price_out": 0.50, "price_cache_read": 0.01, "effort": "low"},
    "claude-opus-5-5": {"price_in": 4.00, "price_out": 20.00, "price_cache_read": 0.20, "effort": "low"},
}
CACHE_WRITE_MULT = 1.25
LLM_MODES = ["zero_shot", "few_shot"]
LLM_WORKERS = 8
LLM_MAX_TOKENS = 2048  # room for adaptive thinking plus the short JSON answer; only used tokens are billed

# USD -> INR, open.er-api.com, fetched 10 Dec 2026 00:02 UTC
USD_INR = 92.64

# business numbers from the case (Table 91.2 and Task 91.3)
MONTHLY_MESSAGES = 2_000_000
PHISHING_SHARE = 0.20
LR_COST_PER_MILLION_INR = 150  # the case's CPU-server figure; our measured CPU time is reported next to it
CASCADE_BAND = (0.2, 0.8)       # baseline phishing probability that gets sent to the LLM (Task 91.4b)
