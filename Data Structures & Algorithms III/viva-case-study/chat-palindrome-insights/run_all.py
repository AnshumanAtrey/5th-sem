"""Regenerate every result the report and the website show.

    python3.12 run_all.py              # tests + benchmark + sample-chat insights (about 30 s)
    python3.12 run_all.py --skip-bench # keep the last benchmark

Writes results/tests.json, results/benchmark.*, results/sample_chat_insights.json, docs/img/benchmark.png,
and copies the JSON the website reads into web/public/data/.
"""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RESULTS = ROOT / "results"
WEB_DATA = ROOT / "web" / "public" / "data"


def main() -> None:
    RESULTS.mkdir(exist_ok=True)
    env = dict(os.environ, REPORT_JSON=str(RESULTS / "tests.json"))
    tests = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"], cwd=ROOT, env=env)

    if "--skip-bench" not in sys.argv:
        subprocess.run([sys.executable, "bench/benchmark.py"], cwd=ROOT, check=True)

    sys.path.insert(0, str(ROOT))
    from palindrome import chat_insights
    messages = [m for m in (ROOT / "data" / "sample_chat.txt").read_text(encoding="utf-8").splitlines() if m.strip()]
    insights = {rule: chat_insights(messages, rule) for rule in ("letters", "exact")}
    (RESULTS / "sample_chat_insights.json").write_text(json.dumps(insights, ensure_ascii=False, indent=1), encoding="utf-8")

    WEB_DATA.mkdir(parents=True, exist_ok=True)
    for name in ("tests.json", "benchmark.json", "sample_chat_insights.json"):
        shutil.copy(RESULTS / name, WEB_DATA / name)
    print(f"results/ and web/public/data/ updated · tests exit code {tests.returncode}")
    sys.exit(tests.returncode)


if __name__ == "__main__":
    main()
