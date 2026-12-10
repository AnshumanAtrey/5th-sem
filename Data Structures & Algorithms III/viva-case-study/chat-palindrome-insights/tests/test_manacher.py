"""Manacher itself: odd and even palindromes, edge cases, ties, the radius array and the linear bound."""
import pytest

from palindrome import Span, longest, radii


def find(s: str) -> str:
    span = longest(list(s))
    return s[span.start:span.end + 1] if span.length else ""


@pytest.mark.parametrize("text, expected", [
    ("xracecary", "racecar"),
    ("aba", "aba"),
    ("abcdcbz", "bcdcb"),
])
def test_odd_length(text, expected):
    """Odd-length palindrome: the centre is a character."""
    assert find(text) == expected


@pytest.mark.parametrize("text, expected", [
    ("xabbay", "abba"),
    ("aa", "aa"),
    ("cbbd", "bb"),
])
def test_even_length(text, expected):
    """Even-length palindrome: the centre is the gap between two characters (a # in the transformed string)."""
    assert find(text) == expected


def test_empty():
    """Empty message: no palindrome, Span(-1, -1)."""
    assert longest([]) == Span(-1, -1)
    assert longest([]).length == 0


def test_single_character():
    """One character is a palindrome of length 1."""
    assert longest(list("z")) == Span(0, 0)


def test_two_different_characters():
    """No repeated neighbour: the answer is the first character."""
    assert longest(list("ab")) == Span(0, 0)


def test_no_palindrome_longer_than_one():
    """All characters different: length 1, leftmost."""
    assert longest(list("abcdefg")) == Span(0, 0)


@pytest.mark.parametrize("n", [1, 2, 3, 4, 5, 10, 11])
def test_all_same_character(n):
    """A run of one character is entirely a palindrome, for odd and even n."""
    assert longest(list("a" * n)) == Span(0, n - 1)


def test_whole_message_is_palindrome():
    """The whole message is the answer."""
    assert find("malayalam") == "malayalam"


def test_palindrome_at_start_and_at_end():
    """Palindromes touching either edge are found (the sentinels stop the expansion there)."""
    assert find("abbaxyz") == "abba"
    assert find("xyzabba") == "abba"


def test_tie_returns_leftmost():
    """Two palindromes of equal length: the leftmost wins, a stated and tested rule."""
    assert longest(list("abacdc")) == Span(0, 2)


def test_radius_array_by_hand():
    """The p[] array for "abba" matches the hand-worked table: L # a # b # b # a # R."""
    assert radii(list("abba")) == [0, 0, 1, 0, 1, 4, 1, 0, 1, 0, 0]


def test_radius_equals_original_length():
    """p[i] in the transformed string equals the palindrome's length in the original string."""
    p = radii(list("xracecary"))
    assert max(p) == len("racecar")


@pytest.mark.parametrize("text", ["a" * 2000, "ab" * 1000, "abcde" * 400, "abacaba" * 300])
def test_comparisons_are_linear(text):
    """Character comparisons never exceed 2 x (2n + 3): the right edge only moves right (amortised O(n))."""
    stats = {}
    longest(list(text), stats)
    assert stats["positions"] == 2 * len(text) + 3
    assert stats["comparisons"] <= 2 * stats["positions"]
