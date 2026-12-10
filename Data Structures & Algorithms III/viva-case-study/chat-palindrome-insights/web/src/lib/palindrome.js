// The browser copy of palindrome/ (Python): the same Manacher, the same two rules, the same answers.
// tests/test_parity_js.py runs this file under Node on 2,000 messages and checks it agrees with Python.
// Positions are code points (Array.from), the same indices Python uses, so an emoji counts as one.

const SEP = Symbol("#")
const LEFT = Symbol("^")
const RIGHT = Symbol("$")

export const isSep = (x) => x === SEP
export const isSentinel = (x) => x === LEFT || x === RIGHT

/** [L, #, t0, #, t1, #, ..., #, R]: 2n + 3 positions, a centre for every odd and even palindrome. */
export function transform(tokens) {
  const t = [LEFT, SEP]
  for (const token of tokens) t.push(token, SEP)
  t.push(RIGHT)
  return t
}

/**
 * Manacher. Returns p (radius at every transformed position, = palindrome length in original tokens), the
 * transformed array t, comparison counts, and, if asked, one trace step per position for the stepper.
 */
export function radii(tokens, { trace = false } = {}) {
  const t = transform(tokens)
  const p = new Array(t.length).fill(0)
  const steps = []
  let centre = 0
  let right = 0
  let expansions = 0
  let failed = 0
  for (let i = 1; i < t.length - 1; i++) {
    const inside = i < right
    const mirror = 2 * centre - i
    if (inside) p[i] = Math.min(right - i, p[mirror])
    const reused = p[i]
    while (t[i + p[i] + 1] === t[i - p[i] - 1]) {
      p[i]++
      expansions++
    }
    failed++
    const moved = i + p[i] > right
    if (trace) steps.push({ i, inside, mirror: inside ? mirror : null, reused, radius: p[i], grown: p[i] - reused, centre, right, moved })
    if (moved) {
      centre = i
      right = i + p[i]
    }
  }
  return { t, p, steps, stats: { positions: t.length, expansions, failed, comparisons: expansions + failed } }
}

/** Longest palindrome as token positions {start, end} (inclusive); leftmost on a tie; {-1, -1} when empty. */
export function longest(tokens) {
  if (!tokens.length) return { start: -1, end: -1, length: 0 }
  const { p } = radii(tokens)
  let bestCentre = 0
  let bestLen = 0
  for (let i = 0; i < p.length; i++) {
    if (p[i] > bestLen) {
      bestCentre = i
      bestLen = p[i]
    }
  }
  const start = Math.floor((bestCentre - 1 - bestLen) / 2)
  return { start, end: start + bestLen - 1, length: bestLen }
}

const LETTER_OR_DIGIT = /^[\p{L}\p{N}]$/u
const MARK = /^\p{M}$/u

/**
 * The stated rule. letters (default): only letters and digits count, case ignored, a combining mark stays
 * with the letter before it; spaces, punctuation and emoji are skipped. exact: every code point counts.
 * Returns the tokens and, for each, its [first, last] code-point index in the original text.
 */
export function tokenize(text, rule = "letters") {
  const chars = Array.from(text)
  if (rule === "exact") return { chars, tokens: chars, spans: chars.map((_, i) => [i, i]) }
  if (rule !== "letters") throw new Error(`unknown rule ${rule}`)
  const tokens = []
  const spans = []
  chars.forEach((ch, i) => {
    if (LETTER_OR_DIGIT.test(ch)) {
      tokens.push(ch.toLowerCase())
      spans.push([i, i])
    } else if (MARK.test(ch) && spans.length && spans[spans.length - 1][1] === i - 1) {
      tokens[tokens.length - 1] += ch
      spans[spans.length - 1] = [spans[spans.length - 1][0], i]
    }
  })
  return { chars, tokens: tokens.map((x) => x.normalize("NFC")), spans }
}

/** One message in, its longest palindrome out, as inclusive code-point positions in that message. */
export function analyse(text, rule = "letters") {
  const { chars, tokens, spans } = tokenize(text, rule)
  const span = longest(tokens)
  if (!span.length) return { rule, start: -1, end: -1, palindrome: "", letters: 0, compared: "" }
  const start = spans[span.start][0]
  const end = spans[span.end][1]
  return {
    rule,
    start,
    end,
    palindrome: chars.slice(start, end + 1).join(""),
    letters: span.length,
    compared: tokens.slice(span.start, span.end + 1).join(""),
  }
}
