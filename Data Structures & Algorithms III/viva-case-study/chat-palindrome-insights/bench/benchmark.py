"""Time and comparison counts for Manacher and expand-around-centre as the message grows.

    python3.12 bench/benchmark.py        (from the project folder; about 20 seconds)

Writes results/benchmark.csv, results/benchmark.json and docs/img/benchmark.png. Inputs:
  worst   n copies of one letter ("aaaa..."): every centre of expand-around-centre grows to an edge
  laugh   "hahaha..." n characters long: the same trap in a real chat message
  random  n random letters and spaces: a long, ordinary message, where palindromes are short
Brute force is not timed here: it is O(n^3) and serves as the answer key in tests/test_crosscheck.py.
Times are the median of 3 runs on this laptop; comparison counts are exact and machine-independent.
"""
import csv
import json
import random
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from palindrome import expand_around_centre, longest  # noqa: E402

SIZES = [100, 1_000, 10_000, 100_000, 1_000_000]
QUADRATIC = [100, 300, 1_000, 3_000, 10_000]  # past 10,000 one quadratic run takes over 3 s
PLAN = {  # algorithm -> input kind -> sizes
    "manacher": {"worst": SIZES, "laugh": SIZES, "random": SIZES},
    "expand_around_centre": {"worst": QUADRATIC, "laugh": QUADRATIC, "random": SIZES},
}


def make(kind: str, n: int) -> list[str]:
    if kind == "worst":
        return ["a"] * n
    if kind == "laugh":
        return list(("ha" * (n // 2 + 1))[:n])
    rng = random.Random(n)
    return [rng.choice("abcdefghijklmnopqrstuvwxyz ") for _ in range(n)]


def run(algo: str, tokens: list[str]) -> tuple[float, int | None]:
    stats: dict = {}
    t0 = time.perf_counter()
    if algo == "manacher":
        longest(tokens, stats)
    else:
        expand_around_centre(tokens, stats)
    return time.perf_counter() - t0, stats.get("comparisons")


def main() -> None:
    rows = []
    for algo, kinds in PLAN.items():
        for kind, sizes in kinds.items():
            for n in sizes:
                tokens = make(kind, n)
                reps = 3 if n <= 100_000 else 1
                runs = [run(algo, tokens) for _ in range(reps)]
                secs = statistics.median(r[0] for r in runs)
                rows.append({"algorithm": algo, "input": kind, "n": n, "seconds": round(secs, 6), "comparisons": runs[0][1]})
                print(f"{algo:22} {kind:6} n={n:>9,}  {secs * 1000:10.2f} ms  comparisons={runs[0][1]}")

    out = ROOT / "results"
    out.mkdir(exist_ok=True)
    with open(out / "benchmark.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    (out / "benchmark.json").write_text(json.dumps({"python": sys.version.split()[0], "rows": rows}, indent=1))

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(7.2, 4.2), dpi=150)
    style = {"manacher": ("#257de0", "Manacher"), "expand_around_centre": ("#f47230", "Expand around centre")}
    for algo, (colour, label) in style.items():
        for kind, dash in (("worst", "-"), ("laugh", "--"), ("random", ":")):
            pts = [(r["n"], r["seconds"]) for r in rows if r["algorithm"] == algo and r["input"] == kind]
            if pts:
                ax.plot(*zip(*pts), dash, marker="o", ms=3.5, color=colour, label=f"{label} · {kind} input")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("message length n (characters)")
    ax.set_ylabel("seconds (median of 3)")
    ax.set_title("Longest palindrome: time against message length (log-log)", fontsize=10)
    ax.grid(True, which="major", color="#e8e9ed")
    ax.legend(fontsize=7, frameon=False)
    fig.tight_layout()
    img = ROOT / "docs" / "img"
    img.mkdir(parents=True, exist_ok=True)
    fig.savefig(img / "benchmark.png")
    print("wrote results/benchmark.csv, results/benchmark.json, docs/img/benchmark.png")


if __name__ == "__main__":
    main()
