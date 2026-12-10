"""The two simpler algorithms Manacher is compared against: same answers, worse growth.

brute_force: try every substring and check it, O(n^3) time. Too slow for real messages; it is the
    ground truth for the random cross-check tests.
expand_around_centre: grow a palindrome outwards from each of the 2n - 1 centres, O(n^2) time in the worst
    case (a run of one repeated character), O(1) extra space. Fine for short chats, quadratic on long text.
Both return the leftmost of equal-length palindromes, like manacher.longest, so their answers can be compared.
"""
from __future__ import annotations

from typing import Hashable, Sequence

from .manacher import Span


def _is_palindrome(tokens: Sequence[Hashable], i: int, j: int) -> bool:
    while i < j:
        if tokens[i] != tokens[j]:
            return False
        i, j = i + 1, j - 1
    return True


def brute_force(tokens: Sequence[Hashable]) -> Span:
    n = len(tokens)
    best = Span(-1, -1)
    for i in range(n):
        for j in range(n - 1, i + best.length - 1, -1):  # only substrings longer than the best so far
            if _is_palindrome(tokens, i, j):
                best = Span(i, j)
                break
    return best


def expand_around_centre(tokens: Sequence[Hashable], stats: dict | None = None) -> Span:
    n = len(tokens)
    best = Span(-1, -1)
    comparisons = 0
    for c in range(2 * n - 1):  # even c: centre on token c/2; odd c: centre between two tokens
        lo, hi = c // 2, c // 2 + c % 2
        while lo >= 0 and hi < n:
            comparisons += 1
            if tokens[lo] != tokens[hi]:
                break
            lo, hi = lo - 1, hi + 1
        if hi - lo - 1 > best.length:
            best = Span(lo + 1, hi - 1)
    if stats is not None:
        stats.update(comparisons=comparisons)
    return best
