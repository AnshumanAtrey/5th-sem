# Case Study 31 – Chat Message Palindrome Insights

Data Structures and Algorithm III · Semester V major project · Anshuman Atrey (B.Tech CSE 2024–28, 150096724029) ·
project viva 11 December 2026

The report follows the four evaluation parameters: problem definition (section 1), implementation of the algorithm
(sections 2–3), data structures and complexity (section 4), and implementation, testing and validation (sections 5–6).
Every number in it comes from `python3.12 run_all.py` on the submitted code.

## 1. Problem definition and understanding

**The case.** A messaging application wants to identify the longest palindromic substring in user-entered text for a
text-analysis feature. Topics: Manacher's algorithm, palindrome centres, linear-time string processing. Expected
outcomes: find the longest palindrome, return its start and end indices, and handle spaces and punctuation according
to a stated rule.

**The computational model.** A message is a sequence of n characters (Unicode code points, so an emoji counts as one
position). The output is the pair (start, end) of inclusive indices into the original message, plus the substring
`message[start..end]`. A substring is a palindrome when it reads the same forwards and backwards *under the
comparison rule*.

**The stated rule for spaces, punctuation and case.**

| rule | what is compared | example |
|---|---|---|
| **letters** (default) | letters and digits only; upper and lower case are equal; spaces, punctuation, emoji and symbols are skipped; a combining mark (a Hindi vowel sign, an accent) stays with the letter before it | "Was it a car or a cat I saw?" → start 0, end 26: *Was it a car or a cat I saw* |
| **exact** | every character exactly as typed | the same message → " a " (3 characters) |

Why letters is the default: chat users write sentence palindromes with spaces and punctuation ("Madam, I'm Adam"),
capitals carry no meaning in a palindrome, and emoji are decoration. The span is still reported in the *original*
message, starting and ending on a counted character, so the feature can highlight exactly what the user typed.

Two further rules complete the definition. On a tie the **leftmost** longest palindrome is returned. A message with no
counted characters (empty, or only punctuation and emoji under the letters rule) returns start = end = −1.

**Input / output examples** (letters rule, from `python3.12 cli.py`):

| message | palindrome returned | start, end | letters compared |
|---|---|---|---|
| `Was it a car or a cat I saw? 😹` | Was it a car or a cat I saw | 0, 26 | 19 |
| `Madam, I'm Adam. jk it's Riya 😂` | Madam, I'm Adam | 0, 14 | 11 |
| `bro my OTP is 12321, don't share it lol` | 12321 | 14, 18 | 5 |
| `मलयालम बोलते हो क्या?` | मलयालम | 0, 5 | 5 (म-ल-या-ल-म) |
| `racecar 🏎️ racecar` | racecar 🏎️ racecar | 0, 17 | 14 |
| `noon meeting at 12:21, ok?` | noon (ties with 1221, leftmost wins) | 0, 3 | 4 |
| `xabbay` | abba (even length) | 1, 4 | 4 |
| `!!! 😂😂` | none | −1, −1 | 0 |

## 2. Algorithm selection

| approach | time | extra space | why not / why |
|---|---|---|---|
| Brute force: check every substring | O(n³) | O(1) | 10¹⁸ steps for a 10⁶-character message; used only as the answer key in tests |
| Dynamic programming table `pal[i][j]` | O(n²) | O(n²) | a 10⁶ × 10⁶ table is 10¹² cells |
| Expand around each of the 2n − 1 centres | O(n²) worst | O(1) | simple and fast on ordinary text, but quadratic on repetitive text such as "hahaha…" (measured in section 4) |
| Hashing + binary search on the radius | O(n log n) | O(n) | slower bound, and a hash collision can give a wrong answer |
| Palindromic tree (eertree) | O(n) | O(n · alphabet) | linear, but a heavier structure for a question Manacher answers directly |
| **Manacher (1975)** | **O(n)** | **O(n)** | **linear in the worst case, deterministic, two arrays and two integers** |

Manacher is chosen because chat input is adversarial by nature: people send "hahahahaha", "aaaaaaa", "lolololol".
Those are exactly the inputs that make expand-around-centre quadratic, while Manacher's bound holds for every input.

## 3. Implementation of the algorithm

**Step 1, transform.** Put a separator `#` between characters and a different sentinel at each end:
`abba → ^ # a # b # b # a # $` (2n + 3 positions). Every palindrome, odd or even, now has a centre, and the
sentinels never match anything, so the expansion loop needs no bounds check.

**Step 2, one left-to-right pass.** `p[i]` is the radius of the longest palindrome centred at position i; in the
transformed string the radius equals the palindrome's length in the original message. Two integers track the
palindrome that reaches furthest right so far: its `centre` and its `right` edge.

```python
for i in range(1, len(t) - 1):
    if i < right:                                  # i lies inside a known palindrome
        p[i] = min(right - i, p[2 * centre - i])   # its mirror's radius is already known
    while t[i + p[i] + 1] == t[i - p[i] - 1]:      # expand only beyond what is known
        p[i] += 1
    if i + p[i] > right:                           # a new furthest-right palindrome
        centre, right = i, i + p[i]
```

The mirror rule is the whole trick: inside a palindrome the right half mirrors the left half, so the radius at the
mirror position `2·centre − i` is a free lower bound, capped at the right edge because nothing beyond the edge is
known yet.

**Step 3, read the answer.** Take the largest `p[i]` (the first one on a tie) and convert back:
`start = (i − 1 − p[i]) / 2`, `end = start + p[i] − 1`.

**Worked example, `abba`:**

| i | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| t[i] | ^ | # | a | # | b | # | b | # | a | # | $ |
| p[i] | 0 | 0 | 1 | 0 | 1 | **4** | 1 | 0 | 1 | 0 | 0 |

The maximum is p[5] = 4, so start = (5 − 1 − 4) / 2 = 0 and end = 3: the whole of "abba". At i = 6, 7 and 8 the
radius comes from the mirror (positions 4, 3, 2) and each costs one failed comparison.

**Step 4, the rule and the mapping back.** `rules.py` turns the message into tokens (what Manacher compares) and
remembers, for every token, which original characters it came from. Manacher runs on the tokens, and the token span
maps straight back to (start, end) in the message.

**Code layout:**

| file | responsibility |
|---|---|
| `palindrome/manacher.py` | `transform`, `radii` (with comparison counts), `longest` |
| `palindrome/rules.py` | the letters and exact rules: tokens plus their positions in the message |
| `palindrome/insights.py` | `analyse(message)` for one message, `chat_insights(messages)` for a whole chat |
| `palindrome/baselines.py` | brute force and expand-around-centre, for testing and benchmarking |
| `cli.py` | command line: one message, or a chat file |
| `web/src/lib/palindrome.js` | the same algorithm for the demonstration website, checked against Python |

## 4. Data structures and complexity analysis

**Data structures.** Arrays, because the mirror step needs constant-time access to an arbitrary earlier position:

| structure | size | holds |
|---|---|---|
| `tokens`, `spans` | n | the compared characters and their (first, last) index in the message |
| `t` | 2n + 3 | the transformed sequence with separators and sentinels |
| `p` | 2n + 3 | the radius at every centre |
| `centre`, `right` | 2 integers | the furthest-reaching palindrome so far |

**Time, O(n).** Each position ends its while-loop with exactly one failed comparison: at most 2n + 3 in total. Every
successful comparison extends a palindrome past the current right edge, after which `right` moves to the new edge.
`right` only moves right and never passes 2n + 3, so successful comparisons also total at most 2n + 3. Hence at most
2(2n + 3) comparisons for any input. The program counts its comparisons, and `tests/test_manacher.py` and
`tests/test_large.py` assert this bound. On a run of one repeated letter it measures exactly 4n.

**Space, O(n):** two arrays of 2n + 3 entries plus the token lists.

**Measured** (MacBook, Python 3.12, median of 3 runs; comparisons are exact and machine-independent):

| n | input | Manacher time | Manacher comparisons | expand-around-centre time | expand comparisons |
|---:|---|---:|---:|---:|---:|
| 1,000 | aaaa… | 0.73 ms | 4,000 | 27.12 ms | 500,500 |
| 10,000 | aaaa… | 10.08 ms | 40,000 | 2,836.67 ms | 50,005,000 |
| 1,000,000 | aaaa… | 738.10 ms | 4,000,000 | not run (quadratic) | |
| 10,000 | hahaha… | 7.31 ms | 39,999 | 1,415.63 ms | 25,014,999 |
| 1,000,000 | hahaha… | 734.87 ms | 3,999,999 | not run (quadratic) | |
| 1,000,000 | random letters | 430.56 ms | 3,075,161 | 361.82 ms | 3,076,725 |

![time against message length, log-log](img/benchmark.png)

On repetitive text, expand-around-centre does n(n + 1)/2 comparisons: 50,005,000 at n = 10,000, against Manacher's
40,000. At the measured ~57 ns per comparison, a 1,000,000-character "hahaha…" message would take expand-around-centre
an estimated 4 hours and Manacher 0.73 s. On random text the two are equal (palindromes there are short, so
expanding stops at once). Manacher's advantage is the guarantee on bad inputs, not speed on easy ones.

**Limitations.**

- **Python's constant factor and memory:** 0.57 s and about 105 MB at peak for a 1,000,000-character message, because
  a Python list stores a pointer per entry. Two `int32` arrays in C++ or Rust would need about 8 MB and run tens of
  times faster. Typical chat messages are under 1,000 characters, which take under 1 ms.
- **Characters are Unicode code points, not what the eye sees.** A combining mark is attached to its letter under
  the letters rule, but multi-code-point emoji (family emoji joined by zero-width joiners, skin tones) and Indic
  conjuncts are not segmented into grapheme clusters (Unicode UAX #29). Under the exact rule such a sequence counts
  as several characters.
- **Case is compared with simple lower-casing**, not full case folding ("ß" does not equal "ss").
- **One answer per message:** the longest, leftmost on a tie. The radius array already holds every palindrome
  centre, so counting all palindromic substrings would be an O(n) extension.
- **The letters rule can join words:** "ok see you" yields "ee". The chat insights therefore count a message only
  when its palindrome has 3 or more letters.
- **Not streaming:** the whole message must be in memory.

## 5. Implementation, testing and validation

`python3.12 -m pytest` runs **53 tests in about 3 seconds, all passing** (`results/tests.json`):

| file | tests | what they establish |
|---|---:|---|
| `test_manacher.py` | 26 | odd and even centres, empty, one character, all-same runs (odd and even n), no repeats, edges, the leftmost tie rule, the hand-worked `abba` radius table, and the 2(2n + 3) comparison bound |
| `test_rules.py` | 16 | the stated rule: sentence palindromes, case, digits (OTP 12321), emoji, Hindi vowel signs, accents in both Unicode forms, messages without letters, an unknown rule rejected, and 1,000 random messages whose reported slice is checked |
| `test_crosscheck.py` | 6 | **9,000 random strings against brute force and 6,000 against expand-around-centre: identical answers**, plus 3,000 chat-like strings under both rules |
| `test_large.py` | 4 | 1,000,000 identical letters (bound holds), 1,000,000 random letters in seconds, 100,000 against expand-around-centre, and a 20,001-letter palindrome hidden in 200,000 letters, found at the exact position |
| `test_parity_js.py` | 1 | the website's JavaScript gives the Python answer on 2,000 messages × 2 rules |

Boundary cases covered: empty input, a single character, two characters, the palindrome at the very start and the
very end, the whole message, ties, all characters equal, no characters to compare, and 10⁶-character inputs.

One test failed during development, and it was the test that was wrong: random filler on both sides of a hidden
palindrome happened to mirror itself, so the true longest palindrome was 2 characters wider on each side. Using
different filler letters on each side fixed the test; the algorithm was right.

## 6. Demonstration

**Command line.**

```text
$ python3.12 cli.py "Was it a car or a cat I saw?"
longest palindrome: 'Was it a car or a cat I saw'
start 0, end 26 (inclusive), 19 compared characters, rule: letters

$ python3.12 cli.py --file data/sample_chat.txt
21 of 24 messages hold a palindrome of 3+ letters (rule: letters)
   21 letters  [0, 26]  "Was it Eliot's toilet I saw"  in  "Was it Eliot's toilet I saw?"
   19 letters  [0, 26]  'Was it a car or a cat I saw'  in  'Was it a car or a cat I saw? 😹'
   19 letters  [0, 24]  'Mr. Owl ate my metal worm'  in  'Mr. Owl ate my metal worm 🐛'
   14 letters  [0, 16]  'Never odd or even'  in  "Never odd or even. that's the rule"
   14 letters  [0, 17]  'racecar 🏎️ racecar'  in  'racecar 🏎️ racecar'
```

`data/sample_chat.txt` is a 24-message chat written for this demonstration (English, Hinglish, Hindi and emoji); no
real user data is used.

**Website** (`web/`, `cd web && bun install && bun run build && bun run start`, then http://localhost:3000):

- a live analyser for any typed message under both rules;
- a step-by-step Manacher stepper showing `t`, `p`, the mirror, the centre and the right edge at every position;
- the benchmark charts;
- the test table, read from the test run.

## References

1. G. Manacher, "A New Linear-Time 'On-Line' Algorithm for Finding the Smallest Initial Palindrome of a String",
   *Journal of the ACM* 22(3), 346–351, 1975. doi:10.1145/321892.321896
2. CP-Algorithms, "Manacher's Algorithm – Finding all sub-palindromes in O(N)",
   https://cp-algorithms.com/string/manacher.html (the syllabus's string-algorithms reference)
3. M. Rubinchik and A. M. Shur, "EERTREE: An efficient data structure for processing palindromes in strings",
   *European Journal of Combinatorics* 68, 249–265, 2018.
4. Unicode Standard Annex #29, "Unicode Text Segmentation", https://www.unicode.org/reports/tr29/
5. LeetCode problem 5, "Longest Palindromic Substring", https://leetcode.com/problems/longest-palindromic-substring/
