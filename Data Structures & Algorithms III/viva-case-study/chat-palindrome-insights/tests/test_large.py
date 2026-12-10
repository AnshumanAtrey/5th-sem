"""Large inputs: a 1,000,000-character message, the worst case for the simpler algorithm, and the linear bound."""
import random
import time

from palindrome import analyse, expand_around_centre, longest

N = 1_000_000


def test_million_identical_characters():
    """1,000,000 copies of one letter: the whole message, with at most 2 x (2n + 3) comparisons."""
    stats = {}
    span = longest(["a"] * N, stats)
    assert (span.start, span.end) == (0, N - 1)
    assert stats["comparisons"] <= 2 * stats["positions"]


def test_million_random_letters_runs_in_seconds():
    """A 1,000,000-letter random message finishes in seconds (it would be ~10^12 steps for brute force)."""
    rng = random.Random(1)
    text = "".join(rng.choice("abcdefghijklmnopqrstuvwxyz ") for _ in range(N))
    t0 = time.perf_counter()
    r = analyse(text)
    assert time.perf_counter() - t0 < 30
    assert r["letters"] >= 1


def test_large_random_matches_expand_around_centre():
    """100,000 random characters: Manacher and expand-around-centre agree (random text is easy for both)."""
    rng = random.Random(2)
    s = [rng.choice("ab") for _ in range(100_000)]
    assert longest(s) == expand_around_centre(s)


def test_long_palindrome_hidden_in_noise():
    """A 20,001-letter palindrome buried in 200,000 random letters is found at the exact position."""
    rng = random.Random(3)
    half = "".join(rng.choice("abc") for _ in range(10_000))
    pal = half + "z" + half[::-1]
    # different letters on each side, or the noise could mirror itself and legitimately widen the palindrome
    left = "".join(rng.choice("xy") for _ in range(90_000))
    right = "".join(rng.choice("uv") for _ in range(110_000))
    span = longest(list(left + pal + right))
    assert (span.start, span.end) == (90_000, 90_000 + len(pal) - 1)
