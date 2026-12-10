# Viva: Case Study 31, Chat Message Palindrome Insights

## Five lines to say

1. **What it does.** It finds the longest palindrome in a chat message and returns its start and end positions in
   the original message. Spaces, punctuation, case and emoji are ignored (the stated rule). It uses Manacher's
   algorithm, O(n).
2. **Why this approach.** Chat text is repetitive ("hahaha", "aaaa"), which makes the simple expand-around-centre
   method O(n²): measured, 1.4 s against Manacher's 7 ms on a 10,000-character "hahaha". Manacher stays linear on
   every input because its right edge only ever moves right.
3. **The numbers.** At most 2(2n + 3) comparisons, measured at exactly 4n on "aaaa…". A 1,000,000-character message
   takes 0.57 s. 53 tests pass, and on 9,000 random strings it gives the same answer as brute force.
4. **One limitation.** Python lists cost about 105 MB at peak for a 1,000,000-character message. Characters are also
   Unicode code points, not the glyphs you see: a family emoji counts as several characters under the exact rule.
5. **Next step.** The same radius array already holds every palindrome, so counting all palindromic substrings is
   one more O(n) pass. A C++ version with int32 arrays would cut memory about 12 times.

## Questions they may ask

**Why put `#` between the characters?** So every palindrome has a centre. "aba" is centred on b, but "abba" is
centred between the two b's. After the transform that gap is a `#`, so one loop handles odd and even lengths.

**Why the `^` and `$` at the ends?** They never match anything, so the expansion stops at the edges without an
index check in the loop.

**What is p[i]?** The radius of the longest palindrome centred at position i of the transformed string. Because of
the separators, it equals that palindrome's length in the original message.

**Why `min(right − i, p[mirror])`?** Inside the palindrome [centre − (right − centre), right], the right half
mirrors the left half. So position i starts with at least its mirror's radius. That knowledge stops at the right
edge, so the radius is capped at `right − i`. Beyond the edge we expand by comparing.

**Prove it is O(n).** Every position ends its loop with one failed comparison: at most 2n + 3 failures. Every
successful comparison pushes the right edge one step further, and the edge only moves right, up to 2n + 3. So there
are at most 2(2n + 3) comparisons in total. The code counts them and the tests check the bound.

**Space?** O(n): the transformed array and the radius array, 2n + 3 entries each, plus two integers.

**Two palindromes of the same length?** The leftmost one is returned; a test checks it (`abacdc` → `aba`).

**How does "Madam, I'm Adam" work?** The rule keeps only letters and digits, lower-cased (`madamimadam`), and
remembers where each came from. Manacher runs on those, and the result maps back to positions 0–14 of the
original message.

**Hindi?** A vowel sign stays with its letter, so मलयालम is म-ल-या-ल-म, a palindrome. Code point by code point it
is not one, and a test shows that too.

**What about an empty message, or only emoji?** No letters to compare, so start = end = −1.

**How do you know it is correct?** Brute force is the answer key: 9,000 random strings gave identical answers, and
6,000 more against expand-around-centre. There are also edge cases, a 1,000,000-character input, and the website's
JavaScript checked against Python on 4,000 cases.

**Is Manacher always faster?** No. On random text palindromes are short, and expand-around-centre was slightly faster
(362 against 431 ms at 1,000,000 characters). Manacher wins on the worst case, which in chats is common.

**How is this like KMP or the Z-algorithm?** Same idea: keep a window of what is already known (Z keeps [l, r],
Manacher keeps [centre, right]) and reuse it instead of comparing again.
