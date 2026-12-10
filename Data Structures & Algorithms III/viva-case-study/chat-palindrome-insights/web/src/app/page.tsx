import {
  ArrowsLeftRightIcon, ChartLineIcon, ChatsCircleIcon, CodeIcon, FootprintsIcon, ListChecksIcon, ScalesIcon, StackIcon,
  TableIcon, TerminalWindowIcon, WarningIcon,
} from "@phosphor-icons/react/ssr"
import type { ReactNode } from "react"
import { Analyser } from "@/components/analyser"
import { Stepper } from "@/components/stepper"
import { BenchChart } from "@/components/bench-chart"
import { BenchTable, ChatTable, TestTable, testsByFile } from "@/components/panels"
import { Question, TaskSection } from "@/components/tasks/task"
import { Evidence, EvidenceGroup } from "@/components/tasks/evidence"
import { benchPoint, benchmark, chat, int, ms, testReport } from "@/lib/data"

const CODE = `def radii(tokens):
    t = transform(tokens)        # ^ # a # b # b # a # $   (2n + 3 positions)
    p = [0] * len(t)             # p[i] = palindrome length centred at i
    centre = right = 0           # the palindrome reaching furthest right
    for i in range(1, len(t) - 1):
        if i < right:                                 # inside a known palindrome:
            p[i] = min(right - i, p[2 * centre - i])  # reuse the mirror, capped at the edge
        while t[i + p[i] + 1] == t[i - p[i] - 1]:     # expand only past what is known
            p[i] += 1
        if i + p[i] > right:                          # reaches further right: new centre
            centre, right = i, i + p[i]
    return p

def longest(tokens):
    p = radii(tokens)
    best_centre, best_len = 0, 0
    for i, r in enumerate(p):
        if r > best_len:                        # strictly greater: leftmost on a tie
            best_centre, best_len = i, r
    start = (best_centre - 1 - best_len) // 2   # back to positions in the message
    return start, start + best_len - 1`

function Formula({ children }: { children: ReactNode }) {
  return <div className="rounded-lg border bg-subtle px-4 py-3 font-mono text-[13px] leading-relaxed text-foreground">{children}</div>
}

export default function Home() {
  const s = testReport.summary
  const worst1m = benchPoint("manacher", "worst", 1_000_000)!
  const exp10k = benchPoint("expand_around_centre", "laugh", 10_000)!
  const man10k = benchPoint("manacher", "laugh", 10_000)!
  const expRand = benchPoint("expand_around_centre", "random", 1_000_000)!
  const manRand = benchPoint("manacher", "random", 1_000_000)!
  const presets = chat.letters.rows.filter((r) => r.letters >= 3).map((r) => r.message)
  const files = testsByFile()

  return (
    <>
      <section className="relative overflow-hidden">
        <div aria-hidden className="bg-grid absolute inset-0 -z-10" />
        <div className="section grid gap-10 pt-16 pb-20 sm:pt-24">
          <div className="grid max-w-4xl gap-5">
            <span className="eyebrow-pill w-fit"><ArrowsLeftRightIcon className="size-3.5" /> DSA III · Case Study 31 · project viva 11 December 2026</span>
            <h1 className="heading-xl">The longest palindrome in a chat message, in linear time.</h1>
            <p className="lede max-w-3xl">
              Manacher&apos;s algorithm finds it and returns where it starts and ends in the original message, under a stated rule for spaces, punctuation and
              case. Type anything below: the page runs the same algorithm the 53 tests check.
            </p>
          </div>
          <Analyser presets={presets} />
          <dl className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            {[
              [`${s.passed} / ${s.total}`, "tests pass, in about 3 seconds"],
              ["9,000", "random strings: same answer as brute force"],
              [`${int(worst1m.comparisons)}`, `comparisons for 1,000,000 × “a” (exactly 4n; bound 2(2n + 3))`],
              [ms(man10k.seconds) + " vs " + ms(exp10k.seconds), "Manacher vs expand-around-centre on a 10,000-character “hahaha…”"],
            ].map(([v, k]) => (
              <div key={k} className="card-soft grid gap-1 p-4">
                <dt className="order-2 text-sm text-muted-foreground">{k}</dt>
                <dd className="order-1 text-2xl font-semibold tracking-tight tabular">{v}</dd>
              </div>
            ))}
          </dl>
        </div>
      </section>

      <TaskSection id="problem" num={<><span className="font-semibold text-foreground">Parameter 1</span> · 5 marks</>} title="Problem definition and understanding" tint
        intro="What the case asks, turned into an exact input, output and rule, so every answer below can be checked.">
        <Question id="q-problem" tag="Problem statement" question="A messaging application wants to identify the longest palindromic substring in user-entered text for a text-analysis feature."
          answer={<>
            <p><strong>Input:</strong> a message of n characters (Unicode code points, so an emoji is one position).</p>
            <p><strong>Output:</strong> the inclusive positions <strong>start</strong> and <strong>end</strong> in the original message and the substring between them,
              the longest that reads the same both ways under the rule. On a tie, the <strong>leftmost</strong>. With nothing to compare, start = end = −1.</p>
            <p><strong>Insight over a chat:</strong> run it on every message and keep those with a palindrome of 3 or more letters:
              {" "}{chat.letters.with_palindrome} of {chat.letters.messages} in the demo chat.</p>
          </>}>
          <EvidenceGroup>
            <Evidence id="chat" icon={<ChatsCircleIcon />} title="Every message of the demo chat" hint="Palindrome marked in place, its start and end, and what the exact rule would find instead">
              <ChatTable />
            </Evidence>
          </EvidenceGroup>
        </Question>

        <Question id="q-rule" tag="Expected outcome 3" question="Handle spaces and punctuation according to a stated rule."
          answer={<>
            <p><strong>The letters rule (default).</strong> Only letters and digits are compared, upper and lower case are equal, and spaces, punctuation, emoji
              and symbols are skipped. A combining mark stays with its letter, so Hindi मलयालम reads म-ल-या-ल-म.</p>
            <p>The span is reported in the <strong>original</strong> message and always starts and ends on a compared character, so the app can highlight exactly what was typed:
              &ldquo;Was it a car or a cat I saw?&rdquo; gives 0 to 26, without the question mark.</p>
            <p><strong>The exact rule</strong> (<code className="font-mono text-xs">--rule exact</code>) compares every character as typed, for when punctuation matters.</p>
          </>}>
          <EvidenceGroup>
            <Evidence id="why-rule" icon={<ScalesIcon />} title="Why letters is the default" hint="What chat users mean by a palindrome">
              <ul className="grid list-disc gap-2 pl-5 text-[15px] leading-relaxed text-muted-foreground">
                <li>Sentence palindromes carry spaces and punctuation: &ldquo;Madam, I&apos;m Adam&rdquo;, &ldquo;Never odd or even&rdquo;. Under the exact rule they disappear (&ldquo;ada&rdquo;, &ldquo; o &rdquo;).</li>
                <li>Capitals carry no meaning in a palindrome: &ldquo;Noon&rdquo; is one; the exact rule only finds &ldquo;oo&rdquo;.</li>
                <li>Emoji are decoration: &ldquo;racecar 🏎️ racecar&rdquo; is a 14-letter palindrome either way.</li>
                <li>Digits count, because people send them: an OTP (one-time password) such as 12321 is found.</li>
                <li>The cost: letters can join across words (&ldquo;ok see you&rdquo; gives &ldquo;ee&rdquo;), which is why the chat insight needs 3 or more letters.</li>
              </ul>
            </Evidence>
          </EvidenceGroup>
        </Question>
      </TaskSection>

      <TaskSection id="algorithm" num={<><span className="font-semibold text-foreground">Parameter 2</span> · 5 marks</>} title="Implementation of the algorithm"
        intro="Manacher's algorithm: one left-to-right pass that reuses what it already knows about the mirror image.">
        <Question id="q-find" tag="Expected outcome 1" question="Find the longest palindrome."
          answer={<>
            <p><strong>1. Transform.</strong> Put a separator # between characters and a sentinel at each end: abba becomes ^#a#b#b#a#$. Now every palindrome,
              odd or even, has a centre, and the sentinels stop the loop at the edges.</p>
            <p><strong>2. One pass.</strong> p[i] is the radius at position i, which equals the palindrome&apos;s length in the message. Keep the palindrome that
              reaches furthest right (its <strong>centre</strong> and <strong>right edge</strong>). Inside it, position i mirrors 2·centre − i, so it starts from
              the mirror&apos;s radius, capped at the edge, and only compares beyond the edge.</p>
            <p><strong>3. Answer.</strong> The largest p[i]; on a tie, the first.</p>
          </>}>
          <EvidenceGroup>
            <Evidence id="stepper" icon={<FootprintsIcon />} title="Step through it" hint="The transformed string, p[i], the mirror, the centre and the right edge, one position at a time">
              <Stepper />
            </Evidence>
            <Evidence id="code" icon={<CodeIcon />} title="The code" hint="palindrome/manacher.py, shortened to the algorithm itself">
              <pre className="overflow-x-auto rounded-lg border bg-subtle p-4 font-mono text-[12.5px] leading-relaxed">{CODE}</pre>
            </Evidence>
            <Evidence id="selection" icon={<ScalesIcon />} title="Why Manacher and not the others" hint="Five other ways to find it, and their cost">
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead className="text-left text-xs text-muted-foreground"><tr className="border-b"><th className="py-2 pr-3 font-medium">approach</th><th className="pr-3 font-medium">time</th><th className="pr-3 font-medium">space</th><th className="font-medium">verdict</th></tr></thead>
                  <tbody className="[&_td]:py-2 [&_td]:pr-3 [&_tr]:border-b [&_tr]:border-dashed [&_tr:last-child]:border-0">
                    <tr><td>Brute force: check every substring</td><td className="font-mono">O(n³)</td><td className="font-mono">O(1)</td><td className="text-muted-foreground">10¹⁸ steps for 10⁶ characters; used as the tests&apos; answer key</td></tr>
                    <tr><td>Dynamic programming table</td><td className="font-mono">O(n²)</td><td className="font-mono">O(n²)</td><td className="text-muted-foreground">a 10⁶ × 10⁶ table</td></tr>
                    <tr><td>Expand around each centre</td><td className="font-mono">O(n²) worst</td><td className="font-mono">O(1)</td><td className="text-muted-foreground">fast on ordinary text, quadratic on &ldquo;hahaha…&rdquo; (measured below)</td></tr>
                    <tr><td>Hashing + binary search</td><td className="font-mono">O(n log n)</td><td className="font-mono">O(n)</td><td className="text-muted-foreground">slower bound, and a collision can give a wrong answer</td></tr>
                    <tr><td>Palindromic tree (eertree)</td><td className="font-mono">O(n)</td><td className="font-mono">O(n·σ)</td><td className="text-muted-foreground">linear but heavier for this one question</td></tr>
                    <tr className="font-medium"><td>Manacher (1975)</td><td className="font-mono">O(n)</td><td className="font-mono">O(n)</td><td>linear on every input, deterministic, two arrays: chosen</td></tr>
                  </tbody>
                </table>
              </div>
            </Evidence>
          </EvidenceGroup>
        </Question>

        <Question id="q-indices" tag="Expected outcome 2" question="Return its start and end indices."
          answer={<>
            <Formula>start = (i − 1 − p[i]) / 2<br />end = start + p[i] − 1</Formula>
            <p>That gives positions in the compared characters. Each one remembers where it came from in the message, so the span maps straight back.
              &ldquo;Madam, I&apos;m Adam&rdquo; is compared as madamimadam (positions 0–10), which maps back to 0–14 of the message, punctuation inside included.</p>
          </>}>
          <EvidenceGroup>
            <Evidence id="abba" icon={<TableIcon />} title="Worked example: abba" hint="The full p[] table and the answer read from it">
              <div className="grid gap-3">
                <div className="overflow-x-auto">
                  <table className="text-center font-mono text-sm">
                    <tbody className="[&_td]:border [&_td]:px-2.5 [&_td]:py-1.5 [&_th]:pr-3 [&_th]:text-left [&_th]:font-sans [&_th]:text-xs [&_th]:font-medium [&_th]:text-muted-foreground">
                      <tr><th>i</th>{[0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10].map((i) => <td key={i}>{i}</td>)}</tr>
                      <tr><th>t[i]</th>{"^#a#b#b#a#$".split("").map((c, i) => <td key={i}>{c}</td>)}</tr>
                      <tr><th>p[i]</th>{[0, 0, 1, 0, 1, 4, 1, 0, 1, 0, 0].map((p, i) => <td key={i} className={i === 5 ? "bg-man/12 font-bold" : ""}>{p}</td>)}</tr>
                    </tbody>
                  </table>
                </div>
                <p className="text-[15px] text-muted-foreground">The largest is p[5] = 4: start = (5 − 1 − 4) / 2 = 0 and end = 0 + 4 − 1 = 3, the whole of &ldquo;abba&rdquo;.
                  At i = 6, 7 and 8 the radius comes from the mirror (4, 3, 2) and costs one failed comparison each. A test checks this table.</p>
              </div>
            </Evidence>
          </EvidenceGroup>
        </Question>
      </TaskSection>

      <TaskSection id="complexity" num={<><span className="font-semibold text-foreground">Parameter 3</span> · 5 marks</>} title="Data structures and complexity analysis" tint
        intro="Two arrays and two integers, O(n) time and space, proved and then measured.">
        <Question id="q-complexity" tag="Deliverable" question="Time and space complexity analysis, including limitations."
          answer={<>
            <p><strong>Time O(n).</strong> Each position ends its loop with one failed comparison: at most 2n + 3. Each successful comparison pushes the right edge
              one step further, and the edge only moves right, up to 2n + 3. So there are at most <strong>2(2n + 3)</strong> comparisons on any input. The code counts them:
              on 1,000,000 × &ldquo;a&rdquo; it is exactly {int(worst1m.comparisons)} (4n).</p>
            <p><strong>Space O(n).</strong> The transformed array and the radius array, 2n + 3 entries each, plus the n compared characters with their positions.</p>
            <p><strong>Honest result.</strong> On random text expand-around-centre is just as fast ({ms(expRand.seconds)} against {ms(manRand.seconds)} at 10⁶). On a
              10,000-character &ldquo;hahaha…&rdquo; it needs {int(exp10k.comparisons)} comparisons ({ms(exp10k.seconds)}) against Manacher&apos;s {int(man10k.comparisons)} ({ms(man10k.seconds)}).
              Manacher&apos;s value is the guarantee on the bad inputs chats are full of.</p>
          </>}>
          <EvidenceGroup>
            <Evidence id="bench" icon={<ChartLineIcon />} title="Measured: growth against message length" hint="Comparisons (exact) and time, log-log, both algorithms on three kinds of input">
              <BenchChart rows={benchmark.rows} />
            </Evidence>
            <Evidence id="bench-table" icon={<TableIcon />} title="The numbers" hint={`Python ${benchmark.python}, median of 3 runs; comparisons are machine-independent`}>
              <BenchTable />
            </Evidence>
            <Evidence id="structures" icon={<StackIcon />} title="Data structures used" hint="Arrays, because the mirror needs constant-time access to any earlier position">
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead className="text-left text-xs text-muted-foreground"><tr className="border-b"><th className="py-2 pr-3 font-medium">structure</th><th className="pr-3 font-medium">size</th><th className="font-medium">holds</th></tr></thead>
                  <tbody className="[&_td]:py-2 [&_td]:pr-3 [&_tr]:border-b [&_tr]:border-dashed [&_tr:last-child]:border-0">
                    <tr><td className="font-mono">tokens, spans</td><td className="font-mono">n</td><td className="text-muted-foreground">the compared characters and their first/last position in the message</td></tr>
                    <tr><td className="font-mono">t</td><td className="font-mono">2n + 3</td><td className="text-muted-foreground">the transformed sequence with separators and sentinels</td></tr>
                    <tr><td className="font-mono">p</td><td className="font-mono">2n + 3</td><td className="text-muted-foreground">the radius at every centre</td></tr>
                    <tr><td className="font-mono">centre, right</td><td className="font-mono">2 integers</td><td className="text-muted-foreground">the palindrome that reaches furthest right so far</td></tr>
                  </tbody>
                </table>
              </div>
            </Evidence>
            <Evidence id="limits" icon={<WarningIcon />} title="Limitations" hint="Where it is slow, heavy, or answers a slightly different question">
              <ul className="grid list-disc gap-2 pl-5 text-[15px] leading-relaxed text-muted-foreground">
                <li><strong className="font-medium text-foreground">Python&apos;s constant factor and memory:</strong> 0.57 s and about 105 MB at peak for a 1,000,000-character message (a pointer per list entry). Two int32 arrays in C++ would need about 8 MB. Typical messages take under 1 ms.</li>
                <li><strong className="font-medium text-foreground">Code points, not what the eye sees:</strong> combining marks are attached to their letter, but multi-part emoji (a family joined by zero-width joiners) and Indic conjuncts are not grouped into grapheme clusters (Unicode UAX #29).</li>
                <li><strong className="font-medium text-foreground">Simple lower-casing:</strong> &ldquo;ß&rdquo; does not equal &ldquo;ss&rdquo;.</li>
                <li><strong className="font-medium text-foreground">One answer per message:</strong> the longest, leftmost on a tie. p[] already holds every centre, so counting all palindromes would be one more O(n) pass.</li>
                <li><strong className="font-medium text-foreground">Not streaming:</strong> the whole message must be in memory.</li>
              </ul>
            </Evidence>
          </EvidenceGroup>
        </Question>
      </TaskSection>

      <TaskSection id="testing" num={<><span className="font-semibold text-foreground">Parameter 4</span> · 5 marks</>} title="Implementation, testing and validation"
        intro={`${s.passed} of ${s.total} tests pass in ${s.seconds.toFixed(1)} s: edge cases, the rule, random cross-checks against slower algorithms, a million characters, and this page's JavaScript.`}>
        <Question id="q-tests" tag="Objective 3" question="Test the implementation with normal, boundary, and large-input cases; analyze time and space complexity."
          answer={<>
            <p><strong>Boundary:</strong> empty message, one character, two characters, palindrome at the very start and very end, the whole message, ties, all characters
              equal, nothing to compare.</p>
            <p><strong>Normal:</strong> odd and even palindromes, sentence palindromes, case, digits, emoji, Hindi vowel signs, accents in both Unicode forms.</p>
            <p><strong>Large:</strong> 10⁶ characters, and a 20,001-letter palindrome hidden in 200,000 letters, found at the exact position.</p>
            <p><strong>Validation:</strong> brute force is the answer key. 9,000 random strings gave identical answers, 6,000 more matched expand-around-centre, and this
              page&apos;s JavaScript matched Python on 4,000 cases.</p>
          </>}>
          <EvidenceGroup>
            {files.map(({ file, title, tests }) => (
              <Evidence key={file} id={`tests-${file.replace(/\W+/g, "-")}`} icon={<ListChecksIcon />} title={`${title} (${tests.filter((t) => t.outcome === "passed").length}/${tests.length})`} hint={file}>
                <TestTable tests={tests} />
              </Evidence>
            ))}
          </EvidenceGroup>
        </Question>
      </TaskSection>

      <section className="section pb-24 sm:pb-32">
        <div className="card-soft relative grid justify-items-center gap-5 overflow-hidden px-6 py-14 text-center">
          <div aria-hidden className="bg-grid absolute inset-0 -z-10" />
          <TerminalWindowIcon className="size-7 text-muted-foreground" />
          <h2 className="heading-lg max-w-2xl">Run it yourself.</h2>
          <pre className="max-w-full overflow-x-auto rounded-lg border bg-background px-4 py-3 text-left font-mono text-[13px] leading-relaxed">{`python3.12 cli.py "Was it a car or a cat I saw?"
python3.12 cli.py --file data/sample_chat.txt
python3.12 -m pytest -q`}</pre>
        </div>
      </section>
    </>
  )
}
