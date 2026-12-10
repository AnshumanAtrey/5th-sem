# Chat Message Palindrome Insights: Manacher's algorithm, O(n)

Case Study 31, Data Structures and Algorithm III (Semester V major project, viva 11 December 2026) · Anshuman Atrey ·
B.Tech CSE 2024–28 · case brief: [`../../docs/Case Study 31 - Chat Message Palindrome Insights.pdf`](../../docs/Case%20Study%2031%20-%20Chat%20Message%20Palindrome%20Insights.pdf)

A messaging app wants the longest palindromic substring of a user's message. This project returns it as
**start and end indices in the original message**, under a **stated rule for spaces, punctuation and case**, in
**O(n) time** with Manacher's algorithm.

- Full report, organised by the four evaluation parameters: [`docs/report.md`](docs/report.md) (PDF next to it)
- What to say in the viva: [`docs/VIVA.md`](docs/VIVA.md)

## Results

- **Correct:** 53 tests, all passing. 9,000 random strings gave the same answer as brute force and 6,000 the same as
  expand-around-centre. The website's JavaScript matches Python on 4,000 cases.
- **Linear:** at most 2(2n + 3) comparisons on any input, measured at exactly 4n on "aaaa…". A 1,000,000-character
  message takes 0.57 s.
- **Why Manacher:** on a 10,000-character "hahaha…", expand-around-centre needed 25,014,999 comparisons and 1.4 s;
  Manacher needed 39,999 comparisons and 7 ms. On random text the two are equally fast. Manacher's value is the
  worst-case guarantee.

| message | longest palindrome (letters rule) | start, end |
|---|---|---|
| `Was it a car or a cat I saw? 😹` | Was it a car or a cat I saw | 0, 26 |
| `bro my OTP is 12321, don't share it lol` | 12321 | 14, 18 |
| `मलयालम बोलते हो क्या?` | मलयालम | 0, 5 |
| `xabbay` | abba | 1, 4 |

**The rule.** By default only letters and digits are compared, case is ignored, and spaces, punctuation and emoji are
skipped; a Hindi vowel sign stays with its letter. The span starts and ends on a compared character of the original
message. A tie returns the leftmost palindrome. `--rule exact` compares every character as typed.

## Run it

```bash
python3.12 cli.py "Was it a car or a cat I saw?"      # one message
python3.12 cli.py --rule exact "Was it a car or a cat I saw?"
python3.12 cli.py --file data/sample_chat.txt          # insights over a chat, one message per line
python3.12 -m pytest -q                                # 53 tests, ~3 s (needs pytest; Node for the JS parity test)
python3.12 run_all.py                                  # tests + benchmark + chat insights -> results/ and web/public/data/
```

Python 3.10 or newer; the algorithm uses only the standard library (pytest for the tests, matplotlib for the chart).

**Website** for the demonstration: a live analyser, a step-by-step Manacher stepper, the benchmark charts and the
test table.

```bash
cd web && bun install && bun run build && bun run start   # http://localhost:3000
```

## Layout

| path | what it is |
|---|---|
| `palindrome/manacher.py` | the algorithm: `transform`, `radii` (counts its comparisons), `longest` |
| `palindrome/rules.py` | the letters and exact rules, with positions back into the message |
| `palindrome/insights.py` | `analyse(message)` and `chat_insights(messages)` |
| `palindrome/baselines.py` | brute force (the tests' answer key) and expand-around-centre (the benchmark) |
| `tests/` | 53 tests: edge cases, the rule, random cross-checks, 10⁶-character inputs, JS parity |
| `bench/benchmark.py` | time and comparisons against n → `results/benchmark.*`, `docs/img/benchmark.png` |
| `data/sample_chat.txt` | a 24-message demo chat (English, Hinglish, Hindi, emoji), written for this project |
| `web/` | the demonstration website (Next.js; `web/src/lib/palindrome.js` is the browser copy of the algorithm) |
