"""Manacher's algorithm: the longest palindrome in a sequence of tokens, in O(n) time.

A token is what the comparison rule (rules.py) treats as one character: a single code point in the
"exact" rule, or a lower-cased letter/digit with its combining marks in the "letters" rule. Manacher
only ever asks `token_a == token_b`, so the same code serves both rules.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Hashable, Sequence

# Markers placed in the transformed sequence. Each is a unique object, so it never equals a real token.
_SEP = object()    # between every two tokens: gives even-length palindromes a centre of their own
_LEFT = object()   # sentinels at both ends: they never match anything, so the expansion
_RIGHT = object()  # loop stops at the edges without an index check


@dataclass(frozen=True)
class Span:
    """A palindrome as token positions: start and end are both inclusive. (-1, -1) means no tokens."""
    start: int
    end: int

    @property
    def length(self) -> int:
        return 0 if self.start < 0 else self.end - self.start + 1


def transform(tokens: Sequence[Hashable]) -> list:
    """[L, #, t0, #, t1, #, ..., t(n-1), #, R]: 2n + 3 positions, a centre for every odd and even palindrome."""
    t = [_LEFT, _SEP]
    for token in tokens:
        t.append(token)
        t.append(_SEP)
    t.append(_RIGHT)
    return t


def radii(tokens: Sequence[Hashable], stats: dict | None = None) -> list[int]:
    """p[i] = length, in original tokens, of the longest palindrome centred at position i of transform(tokens).

    centre/right describe the palindrome that reaches furthest right so far. A position inside it starts
    from its mirror's radius (already known), capped at the right edge, and only expands past that edge.
    """
    t = transform(tokens)
    p = [0] * len(t)
    centre = right = 0
    expansions = failed = 0
    for i in range(1, len(t) - 1):
        if i < right:
            mirror = 2 * centre - i
            p[i] = min(right - i, p[mirror])
        while t[i + p[i] + 1] == t[i - p[i] - 1]:
            p[i] += 1
            expansions += 1
        failed += 1  # exactly one failed comparison ends each position's loop
        if i + p[i] > right:
            centre, right = i, i + p[i]
    if stats is not None:
        stats.update(positions=len(t), expansions=expansions, failed=failed, comparisons=expansions + failed)
    return p


def longest(tokens: Sequence[Hashable], stats: dict | None = None) -> Span:
    """The longest palindrome; on a tie, the leftmost one. Empty input gives Span(-1, -1)."""
    if not tokens:
        if stats is not None:
            stats.update(positions=3, expansions=0, failed=0, comparisons=0)
        return Span(-1, -1)
    p = radii(tokens, stats)
    best_centre, best_len = 0, 0
    for i, r in enumerate(p):
        if r > best_len:  # strictly greater keeps the leftmost of equal-length palindromes
            best_centre, best_len = i, r
    start = (best_centre - 1 - best_len) // 2  # back from transformed positions to token positions
    return Span(start, start + best_len - 1)
