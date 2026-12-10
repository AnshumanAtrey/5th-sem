"""The stated rule for spaces, punctuation and case: what counts as one character when we compare.

letters (default, what a chat feature wants):
    only letters and digits count, upper and lower case are the same, and spaces, punctuation, emoji and
    symbols are skipped. A combining mark (a Hindi vowel sign such as the "aa" in "या", or an accent) stays
    with the letter before it, so मलयालम reads as म-ल-या-ल-म. The answer is reported in the ORIGINAL
    message: start = the first counted character, end = the last one, both inclusive.
exact:
    every code point counts as typed, including spaces, punctuation and case.

Both rules produce tokens (what Manacher compares) plus, for each token, the (first, last) index of the
original text it came from, so a palindrome found in tokens maps straight back to the message.
"""
from __future__ import annotations

import unicodedata

RULES = ("letters", "exact")


def tokenize(text: str, rule: str = "letters") -> tuple[list[str], list[tuple[int, int]]]:
    if rule == "exact":
        return list(text), [(i, i) for i in range(len(text))]
    if rule != "letters":
        raise ValueError(f"unknown rule {rule!r}: use one of {RULES}")
    tokens: list[str] = []
    spans: list[tuple[int, int]] = []
    for i, ch in enumerate(text):
        kind = unicodedata.category(ch)[0]  # L letter, N number, M mark, P punctuation, Z space, S symbol...
        if kind in "LN":
            tokens.append(ch.lower())
            spans.append((i, i))
        elif kind == "M" and spans and spans[-1][1] == i - 1:
            tokens[-1] += ch  # the mark belongs to the letter right before it
            spans[-1] = (spans[-1][0], i)
        # anything else is skipped: spaces, punctuation, emoji, symbols, a mark with no letter before it
    # NFC: a precomposed é and e + combining accent become the same token
    return [unicodedata.normalize("NFC", t) for t in tokens], spans
