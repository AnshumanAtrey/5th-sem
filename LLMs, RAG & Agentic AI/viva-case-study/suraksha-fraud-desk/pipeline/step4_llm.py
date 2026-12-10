"""Step 4: run the LLM(s) zero-shot and few-shot over test and new_scam. Costs real money: use --limit for a pilot.
Answers are cached in results/llm_raw/, so a re-run only pays for what is missing."""
import argparse

from config.settings import LLM_MODELS, LLM_MODES
from src.data import prepare
from src.evaluation import costs
from src.llm import prompts, runner


def main(models=None, modes=None, sets=("test", "new_scam"), limit=None):
    train = prepare.load("train")
    for model in models or list(LLM_MODELS):
        for mode in modes or LLM_MODES:
            system = prompts.system_prompt(mode, train)
            for name in sets:
                df = runner.run(prepare.load(name), name, model, mode, system, limit=limit)
                s = costs.llm_usage_summary(df, model)
                print(f"  {name:<9} {model:<17} {mode:<9} answered {s['calls'] - s['errors']}/{s['calls']}  "
                      f"${s['spent_usd']:.4f}  avg out {s['avg_output_tokens']:.0f} tok  p95 {s['p95_ms']:.0f} ms  "
                      f"=> Rs {s['inr_per_million']:,.0f} per 1M msgs", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="*", choices=list(LLM_MODELS))
    ap.add_argument("--modes", nargs="*", choices=LLM_MODES)
    ap.add_argument("--sets", nargs="*", default=["test", "new_scam"], choices=["test", "new_scam"])
    ap.add_argument("--limit", type=int, help="only this many new messages per run (pilot)")
    a = ap.parse_args()
    main(a.models, a.modes, a.sets, a.limit)
