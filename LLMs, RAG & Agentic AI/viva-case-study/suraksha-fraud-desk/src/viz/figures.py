"""Deck charts (PNG, white theme). Colour = model family, fixed order, validated for colour-blind readers
(blue / orange / aqua pass all-pairs). Orange and aqua sit under 3:1 contrast on white, so every mark carries a
visible value label. One y-axis per chart; light gridlines; text in text colours, never the series colour."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from config.settings import FIGURES  # noqa: E402

FAMILY_COLOUR = {"baseline": "#257de0", "haiku": "#f47230", "opus": "#00b894", "cascade": "#666666"}
TEXT, TEXT_2, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"


def family(name):
    n = name.lower()
    return "cascade" if "cascade" in n else "haiku" if "haiku" in n else "opus" if "opus" in n else "baseline"


def _style(ax, title, ylabel):
    ax.set_title(title, loc="left", fontsize=13, color=TEXT, pad=12)
    ax.set_ylabel(ylabel, color=TEXT_2)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(AXIS)
    ax.tick_params(colors=TEXT_2, length=0)


def _legend(ax, families):
    handles = [plt.Rectangle((0, 0), 1, 1, color=FAMILY_COLOUR[f]) for f in families]
    names = {"baseline": "TF-IDF + LR", "haiku": "Claude Haiku 5.5", "opus": "Claude Opus 5.5", "cascade": "cascade"}
    ax.legend(handles, [names[f] for f in families], frameon=False, loc="upper left", bbox_to_anchor=(0, -0.12),
              ncol=len(families), labelcolor=TEXT)


def _save(fig, name):
    FIGURES.mkdir(parents=True, exist_ok=True)
    path = FIGURES / f"{name}.png"
    fig.savefig(path, dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return path


def bars(names, values, title, ylabel, name, fmt="{:.2f}", ylim=(0, 1)):
    fig, ax = plt.subplots(figsize=(8, 4.2))
    fams = [family(n) for n in names]
    ax.bar(range(len(names)), values, width=0.7, color=[FAMILY_COLOUR[f] for f in fams], edgecolor="white", linewidth=2)
    for i, v in enumerate(values):
        ax.text(i, v + (ylim[1] - ylim[0]) * 0.02, fmt.format(v), ha="center", va="bottom", color=TEXT, fontsize=10)
    ax.set_xticks(range(len(names)), [n.replace(" ", "\n", 1) for n in names], color=TEXT_2, fontsize=9)
    ax.set_ylim(ylim[0], ylim[1] * 1.12)  # headroom so value labels never touch the title
    ax.set_yticks([t for t in ax.get_yticks() if ylim[0] <= t <= ylim[1]])
    _style(ax, title, ylabel)
    _legend(ax, list(dict.fromkeys(fams)))
    return _save(fig, name)


def cost_vs_accuracy(points, title, name):
    """points: list of (label, monthly_inr, score, (dx, dy) label offset in points). Log x: costs span 3 orders."""
    fig, ax = plt.subplots(figsize=(8, 4.6))
    for label, cost, score, offset in points:
        ax.scatter(cost, score, s=90, color=FAMILY_COLOUR[family(label)], edgecolor="white", linewidth=2, zorder=3)
        ax.annotate(f"{label}\n{score:.0%} caught · Rs {cost:,.0f}/mo", (cost, score), xytext=offset,
                    textcoords="offset points", fontsize=8.5, color=TEXT)
    ax.set_xscale("log")
    ax.set_xlabel("monthly bill for 2M messages, rupees (log scale)", color=TEXT_2)
    _style(ax, title, "phishing recall on 2026 Indian scams")
    ax.grid(axis="x", color=GRID, linewidth=0.8)
    ax.set_ylim(0, 1.15)
    ax.set_yticks([0, 0.2, 0.4, 0.6, 0.8, 1.0])
    _legend(ax, list(dict.fromkeys(family(p[0]) for p in points)))
    return _save(fig, name)
