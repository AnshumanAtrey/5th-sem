"""Report figures from outputs/results.csv and outputs/metrics/*.csv  ->  ../report/figures/*.png
Palette: validated categorical slots 1-3 (blue, orange, aqua) + a single-hue blue ramp for the confusion matrices."""
import csv
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.transforms import Bbox
from common import OUTPUTS, ROOT, CLAIM_TYPES
from prompts import LABEL, PROMPT_NAMES

FIG = ROOT / "report" / "figures"
SURF, INK, INK2, MUTED, GRID, BASE = "#fcfcfb", "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7"
S1, S2, S3 = "#2a78d6", "#eb6834", "#1baf7a"
BLUES = LinearSegmentedColormap.from_list("blue", ["#fcfcfb", "#cde2fb", "#86b6ef", "#3987e5", "#1c5cab", "#0d366b"])
SHORT = {"zero_shot": "A zero-shot", "few_shot_k3": "B k=3", "few_shot_k5": "B k=5", "few_shot_k8": "B k=8",
         "cot": "C CoT", "few_shot_cot_k5": "D few-shot+CoT"}

plt.rcParams.update({"font.family": ["Helvetica Neue", "Arial", "DejaVu Sans"], "font.size": 9, "axes.edgecolor": BASE,
                     "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2, "axes.facecolor": SURF,
                     "figure.facecolor": SURF, "axes.titlesize": 10, "axes.titleweight": "bold", "axes.titlecolor": INK,
                     "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False})


def rows():
    return {r["prompt"]: r for r in csv.DictReader((OUTPUTS / "results.csv").open())}


def f(r, k):
    return float(r[k]) if r.get(k) not in (None, "") else None


def grid(ax, axis="y"):
    ax.grid(axis=axis, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def place_labels(fig, ax, items, offsets, avoid=()):
    """Direct labels that never overprint each other or another point's marker (avoid = those points): try each
    offset (in points) in turn and keep the first whose rendered box is clear; if none is, keep the last one tried
    rather than drop the label. Call after the layout is final, so the measured boxes are the saved ones."""
    r = fig.canvas.get_renderer()
    rad = 5 * fig.dpi / 72                      # marker radius plus a little air, in pixels
    marks = [((x, y), Bbox.from_bounds(px - rad, py - rad, 2 * rad, 2 * rad))
             for (x, y), (px, py) in zip(avoid, ax.transData.transform(list(avoid)))] if avoid else []
    placed = []
    for x, y, text in items:
        blockers = placed + [b for pt, b in marks if pt != (x, y)]
        for i, (dx, dy) in enumerate(offsets):
            t = ax.annotate(text, (x, y), xytext=(dx, dy), textcoords="offset points", fontsize=7.5, color=INK,
                            ha="left" if dx > 0 else "right" if dx < 0 else "center", va="center")
            box = t.get_window_extent(r).expanded(1.04, 1.2)
            if i == len(offsets) - 1 or not any(box.overlaps(b) for b in blockers):
                break
            t.remove()
        placed.append(box)


def fig_quality(R):
    ps = [p for p in PROMPT_NAMES if p in R]
    fig, ax = plt.subplots(figsize=(7.2, 2.9))
    series = [("claim_type_macro_f1", "claim_type macro-F1", S1), ("urgency_macro_f1", "urgency macro-F1", S2),
              ("extraction_micro_f1", "extraction micro-F1", S3)]
    w = 0.24
    for j, (k, name, c) in enumerate(series):
        xs = [i + (j - 1) * (w + 0.02) for i in range(len(ps))]
        ys = [f(R[p], k) for p in ps]
        err = [f(R[p], k + "_sd") or 0 for p in ps]
        # no value labels: every bar sits at 0.93-1.00, so labelling one maximum hid the ties (several prompts at
        # 1.000) and neighbouring labels collided; the exact numbers are in the report's results table
        ax.bar(xs, ys, width=w, color=c, label=name, yerr=err, error_kw={"elinewidth": 1, "ecolor": INK2, "capsize": 2})
    ax.set_xticks(range(len(ps)), [SHORT[p] for p in ps])
    ax.set_ylim(0, 1.08); ax.set_ylabel("score (0-1)")
    ax.set_title("Quality by prompt (test set, mean of 3 runs; whiskers = 1 sd)", loc="left")
    grid(ax); ax.legend(loc="upper left", bbox_to_anchor=(0, -0.12), ncol=3, fontsize=8)
    fig.tight_layout(); fig.savefig(FIG / "quality_by_prompt.png", dpi=220); plt.close(fig)


def fig_kcurve(R):
    ks = [(0, "zero_shot"), (3, "few_shot_k3"), (5, "few_shot_k5"), (8, "few_shot_k8")]
    ks = [(k, p) for k, p in ks if p in R]
    fig, ax = plt.subplots(figsize=(4.6, 2.9))
    ends, lo = [], 1.0
    for k_, name, c in [("claim_type_macro_f1", "claim_type F1", S1), ("urgency_macro_f1", "urgency F1", S2),
                        ("extraction_micro_f1", "extraction F1", S3)]:
        xs = [k for k, _ in ks]; ys = [f(R[p], k_) for _, p in ks]
        ax.plot(xs, ys, color=c, linewidth=2, marker="o", markersize=7, markeredgecolor=SURF, markeredgewidth=2,
                label=name, solid_capstyle="round")
        ends.append((xs[-1], ys[-1], f"{name} {ys[-1]:.3f}"))
        lo = min(lo, *ys)
    ax.set_xticks([k for k, _ in ks], [("0 (A)" if k == 0 else str(k)) for k, _ in ks])
    # a line may start above zero (its position carries the value, not a bar's length): zoomed so the k=3/5/8
    # movement is visible at all, and the axis label says so
    ax.set_xlim(-0.5, 12.5); ax.set_ylim(max(0, round(lo - 0.03, 2)), 1.005)
    ax.set_xlabel("few-shot examples (k)"); ax.set_ylabel("score (zoomed, not from 0)")
    ax.set_title("Does adding examples keep helping?", loc="left")
    grid(ax); ax.legend(loc="lower right", fontsize=7.5)
    fig.tight_layout()
    # highest line first, and a label may only move down: the stack keeps the lines' top-to-bottom order
    place_labels(fig, ax, sorted(ends, key=lambda e: -e[1]), [(6, 0), (6, -9), (6, -18), (6, -27)])
    fig.savefig(FIG / "fewshot_curve.png", dpi=220); plt.close(fig)


def fig_confusions():
    show = [p for p in ["zero_shot", "few_shot_k8", "cot", "few_shot_cot_k5"]
            if (OUTPUTS / "metrics" / f"confusion_{p}_claim_type.csv").exists()]
    short = {"own_damage": "own dmg", "third_party_liability": "3rd party", "theft": "theft", "total_loss": "total loss",
             "glass_only": "glass", "not_a_claim": "not claim", "INVALID": "invalid"}
    fig, axes = plt.subplots(1, len(show), figsize=(2.05 * len(show) + 0.6, 2.55), squeeze=False)
    for ax, p in zip(axes[0], show):
        rows_ = list(csv.reader((OUTPUTS / "metrics" / f"confusion_{p}_claim_type.csv").open()))
        cols = rows_[0][1:]
        mat = [[int(x) for x in r[1:]] for r in rows_[1:]]
        top = max(max(r) for r in mat) or 1
        ax.imshow(mat, cmap=BLUES, vmin=0, vmax=top, aspect="auto")
        for i, r in enumerate(mat):
            for j, v in enumerate(r):
                if v:
                    ax.text(j, i, str(v), ha="center", va="center", fontsize=7,
                            color="#ffffff" if v > 0.55 * top else INK)
        ax.set_xticks(range(len(cols)), [short[c] for c in cols], rotation=60, ha="right", fontsize=6.5)
        ax.set_yticks(range(len(CLAIM_TYPES)), [short[c] for c in CLAIM_TYPES] if ax is axes[0][0] else [""] * len(CLAIM_TYPES),
                      fontsize=6.5)
        ax.set_title(SHORT[p], fontsize=8.5, loc="left")
        for s in ax.spines.values():
            s.set_visible(False)
        ax.tick_params(length=0)
    axes[0][0].set_ylabel("gold", fontsize=8)
    fig.suptitle("claim_type confusion, test run 1 (rows = gold, columns = predicted)", x=0.01, ha="left",
                 fontsize=9.5, fontweight="bold", color=INK)
    fig.tight_layout(rect=(0, 0, 1, 0.93)); fig.savefig(FIG / "confusion_claim_type.png", dpi=220); plt.close(fig)


def fig_cost(R):
    ps = [p for p in PROMPT_NAMES if p in R]
    fig, ax = plt.subplots(figsize=(4.6, 2.9))
    xs = [f(R[p], "cost_per_1000_usd") for p in ps]; ys = [f(R[p], "fully_correct") for p in ps]
    ax.scatter(xs, ys, s=60, color=S1, edgecolor=SURF, linewidth=2, zorder=3)
    ax.set_xlabel("cost per 1,000 messages (USD, Anthropic list price)")
    ax.set_ylabel("messages fully correct")
    ax.set_xlim(0, max(xs) * 1.35); ax.set_ylim(0, max(1.0, max(ys) * 1.1))
    ax.set_title("What each strategy costs vs what it gets right", loc="left")
    grid(ax, "both")
    fig.tight_layout()
    place_labels(fig, ax, sorted(zip(xs, ys, [SHORT[p] for p in ps])),
                 [(6, 5), (6, -7), (-6, 5), (-6, -7), (0, 10), (0, -11)], avoid=list(zip(xs, ys)))
    fig.savefig(FIG / "cost_vs_quality.png", dpi=220); plt.close(fig)


if __name__ == "__main__":
    FIG.mkdir(parents=True, exist_ok=True)
    R = rows()
    fig_quality(R); fig_kcurve(R); fig_confusions(); fig_cost(R)
    print("figures ->", FIG)
