"""Manacher against the two simpler algorithms on thousands of random inputs: all three must agree."""
import random

import pytest

from palindrome import brute_force, expand_around_centre, longest, tokenize

CASES = 3000


@pytest.mark.parametrize("alphabet", ["ab", "abc", "abcdefghij"])
def test_matches_brute_force(alphabet):
    """3,000 random strings (length 0-40): Manacher gives exactly the brute-force O(n^3) answer."""
    rng = random.Random(len(alphabet))
    for _ in range(CASES):
        s = "".join(rng.choice(alphabet) for _ in range(rng.randint(0, 40)))
        assert longest(list(s)) == brute_force(list(s)), s


@pytest.mark.parametrize("alphabet", ["ab", "abc"])
def test_matches_expand_around_centre(alphabet):
    """3,000 random strings (length 0-200): Manacher gives exactly the expand-around-centre answer."""
    rng = random.Random(100 + len(alphabet))
    for _ in range(CASES):
        s = "".join(rng.choice(alphabet) for _ in range(rng.randint(0, 200)))
        assert longest(list(s)) == expand_around_centre(list(s)), s


def test_matches_brute_force_on_chat_text_under_both_rules():
    """Random chat-like text with case, spaces, punctuation and Hindi: same answer under both rules."""
    rng = random.Random(7)
    pool = list("aAbB ,.!") + ["म", "ल", "ा", "😂"]
    for _ in range(CASES):
        text = "".join(rng.choice(pool) for _ in range(rng.randint(0, 30)))
        for rule in ("letters", "exact"):
            tokens, _ = tokenize(text, rule)
            assert longest(tokens) == brute_force(tokens), (text, rule)
