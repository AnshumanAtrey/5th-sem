"""The stated rule for spaces, punctuation and case, and the start/end indices in the original message."""
import random

import pytest

from palindrome import analyse, tokenize


@pytest.mark.parametrize("text, palindrome, start, end", [
    ("Was it a car or a cat I saw?", "Was it a car or a cat I saw", 0, 26),
    ("A man, a plan, a canal: Panama!", "A man, a plan, a canal: Panama", 0, 29),
    ("Madam, I'm Adam", "Madam, I'm Adam", 0, 14),
    ("Step on no pets!! the sign said it", "Step on no pets", 0, 14),
    ("ok so... Never odd or even. bye", "Never odd or even", 9, 25),
])
def test_letters_rule_ignores_spaces_punctuation_case(text, palindrome, start, end):
    """Letters rule: spaces, punctuation and case are ignored; the span is reported in the original message."""
    r = analyse(text)
    assert (r["palindrome"], r["start"], r["end"]) == (palindrome, start, end)
    assert text[r["start"]:r["end"] + 1] == r["palindrome"]


def test_span_never_starts_or_ends_on_skipped_characters():
    """The reported span starts and ends on a counted letter, never on a space or punctuation mark."""
    r = analyse("...  wow!!  ")
    assert (r["palindrome"], r["start"], r["end"]) == ("wow", 5, 7)


def test_exact_rule_counts_every_character():
    """Exact rule: spaces, punctuation and case all count, so the sentence palindrome is not found."""
    r = analyse("Was it a car or a cat I saw?", "exact")
    assert r["letters"] < 19
    assert r["palindrome"] == r["palindrome"][::-1]


def test_case_is_ignored_only_under_letters_rule():
    """"Noon" is a palindrome under the letters rule, only "oo" under the exact rule."""
    assert analyse("Noon")["palindrome"] == "Noon"
    assert analyse("Noon", "exact")["palindrome"] == "oo"


def test_digits_count_as_letters():
    """Digits are compared too: an OTP like 12321 is a palindrome."""
    r = analyse("bro my OTP is 12321, don't share")
    assert (r["palindrome"], r["start"], r["end"]) == ("12321", 14, 18)


def test_emoji_are_skipped():
    """Emoji are symbols, not letters: "wow 😂 wow" reads as wowwow under the letters rule."""
    r = analyse("wow 😂 wow")
    assert r["palindrome"] == "wow 😂 wow" and r["letters"] == 6


def test_hindi_vowel_signs_stay_with_their_letter():
    """Devanagari: मलयालम is म-ल-या-ल-म under the letters rule; letter by code point it is not a palindrome."""
    r = analyse("मलयालम बोलते हो?")
    assert (r["palindrome"], r["start"], r["end"], r["letters"]) == ("मलयालम", 0, 5, 5)
    assert analyse("मलयालम", "exact")["letters"] == 1


def test_accented_letters_match_in_either_unicode_form():
    """A precomposed é and e + combining accent are the same letter (NFC)."""
    text = "Été"  # Été, the last é written as e + combining acute
    r = analyse(text)
    assert (r["start"], r["end"], r["letters"]) == (0, 3, 3)


def test_message_without_letters():
    """Only punctuation and emoji: no palindrome under the letters rule (start = end = -1)."""
    r = analyse("!!! 😂😂 ???")
    assert (r["start"], r["end"], r["palindrome"]) == (-1, -1, "")


def test_empty_message():
    """Empty message under both rules: no palindrome."""
    for rule in ("letters", "exact"):
        assert analyse("", rule)["start"] == -1


def test_unknown_rule_is_rejected():
    """An unknown rule name raises an error instead of silently picking one."""
    with pytest.raises(ValueError):
        tokenize("abc", "words")


def test_random_messages_map_back_correctly():
    """1,000 random chat-like messages: the reported slice, compared by the rule, is a palindrome."""
    rng = random.Random(31)
    pool = list("abcAB ,.!?'") + ["😂", "म", "ल", "ा", "1", "2"]
    for _ in range(1000):
        text = "".join(rng.choice(pool) for _ in range(rng.randint(0, 30)))
        r = analyse(text)
        tokens, _ = tokenize(r["palindrome"])
        assert tokens == tokens[::-1]
        assert len(tokens) == r["letters"]
        if r["start"] >= 0:
            assert text[r["start"]:r["end"] + 1] == r["palindrome"]
