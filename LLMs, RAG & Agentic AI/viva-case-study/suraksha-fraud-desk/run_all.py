"""Runs the whole experiment in order. Each step is its own module in pipeline/ and can also be run alone:
    python3.12 -m pipeline.step3_baseline
Step 4 calls the Claude API (costs money, answers are cached); --skip-llm reuses whatever answers already exist."""
import argparse
import time

from pipeline import (step0_case_answers, step1_download, step2_prepare, step3_baseline, step4_llm, step5_evaluate,
                      step6_cascade, step7_retrain, step8_figures, step9_web_data)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-llm", action="store_true", help="do not call the API; use cached answers")
    ap.add_argument("--llm-limit", type=int, help="pilot: at most this many new LLM calls per run")
    a = ap.parse_args()

    steps = [("0 case-paper answers", step0_case_answers.main),
             ("1 download datasets", step1_download.main),
             ("2 prepare sets", step2_prepare.main),
             ("3 train baseline", step3_baseline.main)]
    if not a.skip_llm:
        steps.append(("4 LLM classification", lambda: step4_llm.main(limit=a.llm_limit)))
    steps += [("5 evaluate", step5_evaluate.main), ("6 cascade", step6_cascade.main), ("7 weekly retrain", step7_retrain.main),
              ("8 figures", step8_figures.main), ("9 website data", step9_web_data.main)]

    for title, fn in steps:
        t0 = time.time()
        print(f"\n=== step {title}")
        fn()
        print(f"--- done in {time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()
