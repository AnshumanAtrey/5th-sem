"""What the chat feature calls: one message in, its longest palindrome out, as positions in that message."""
from __future__ import annotations

from collections import Counter

from .manacher import longest
from .rules import tokenize


def analyse(text: str, rule: str = "letters", stats: dict | None = None) -> dict:
    """The longest palindrome in one message, mapped back to the original text.

    start/end are inclusive indices (Python code points) into `text`; text[start:end + 1] is the palindrome
    as the user typed it. Under the letters rule `letters` counts the compared characters (punctuation and
    spaces inside the span are shown but not counted). No letters or digits at all gives start = end = -1.
    """
    tokens, spans = tokenize(text, rule)
    span = longest(tokens, stats)
    if span.length == 0:
        return {"rule": rule, "start": -1, "end": -1, "palindrome": "", "letters": 0, "compared": ""}
    start, end = spans[span.start][0], spans[span.end][1]
    return {
        "rule": rule,
        "start": start,
        "end": end,
        "palindrome": text[start:end + 1],
        "letters": span.length,
        "compared": "".join(tokens[span.start:span.end + 1]),
    }


def chat_insights(messages: list[str], rule: str = "letters", min_letters: int = 3, top: int = 5) -> dict:
    """Insights over a whole chat: which messages hold a real palindrome (min_letters or more) and the longest ones."""
    rows = [{"message": m, **analyse(m, rule)} for m in messages]
    hits = [r for r in rows if r["letters"] >= min_letters]
    by_length = sorted(hits, key=lambda r: -r["letters"])  # stable: equal lengths keep chat order
    lengths = Counter(r["letters"] for r in hits)
    return {
        "rule": rule,
        "min_letters": min_letters,
        "messages": len(rows),
        "with_palindrome": len(hits),
        "share": round(len(hits) / len(rows), 4) if rows else 0.0,
        "top": by_length[:top],
        "length_histogram": dict(sorted(lengths.items())),
        "rows": rows,
    }
