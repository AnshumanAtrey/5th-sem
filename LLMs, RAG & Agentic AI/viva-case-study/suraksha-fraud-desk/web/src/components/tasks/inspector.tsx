"use client"

import { useDeferredValue, useEffect, useMemo, useState, type ReactNode } from "react"
import { CircleNotchIcon } from "@phosphor-icons/react/ssr"
import { cn } from "cn"
import { Outcome, Verdict } from "@/components/site/bits"
import { ScoreRuler } from "@/components/landing/score-ruler"
import { loadModel } from "@/components/landing/scorer"
import { tokenize } from "@/lib/ml/tfidf.js"
import { inBand } from "@/lib/cascade"
import { int } from "@/lib/format"
import { RECOMMENDED, type Band, type Label, type Message } from "@/lib/runs"

type Model = { classes: Label[]; terms: string[]; idf: number[]; coef: number[][]; intercept: number[]; index: Map<string, number> }
type Piece = { g: string; j: number; count: number; tf: number; idf: number; df: number; raw: number; x: number; w: number[]; c: number[] }
export type Internals = { n_train: number; vocabulary: number; nonzeros: number; bytes_sparse: number; bytes_dense: number; n_iter: number }

const ORDER: Label[] = ["phishing", "legitimate", "promotional"]
const n3 = (v: number) => v.toFixed(3)
const sg = (v: number) => `${v < 0 ? "−" : "+"}${Math.abs(v).toFixed(3)}`

/** Every number the baseline computes for one SMS, in the order it computes them. */
function trace(m: Model, text: string, n: number) {
  const tokens = tokenize(text) as string[]
  const pairs = tokens.slice(0, -1).map((t, i) => `${t} ${tokens[i + 1]}`)
  const counts = new Map<string, number>()
  for (const g of [...tokens, ...pairs]) counts.set(g, (counts.get(g) || 0) + 1)
  const kept: Piece[] = []
  const dropped: string[] = []
  for (const [g, count] of counts) {
    const j = m.index.get(g)
    if (j === undefined) { dropped.push(g); continue }
    const idf = m.idf[j]
    const tf = 1 + Math.log(count)
    // sklearn keeps only idf; df comes back from its formula idf = ln((1 + n) / (1 + df)) + 1
    kept.push({ g, j, count, tf, idf, df: Math.round((1 + n) / Math.exp(idf - 1) - 1), raw: tf * idf, x: 0, w: [], c: [] })
  }
  const sumSq = kept.reduce((s, k) => s + k.raw * k.raw, 0)
  const length = Math.sqrt(sumSq) || 1
  const ks = ORDER.map((l) => m.classes.indexOf(l))
  for (const k of kept) {
    k.x = k.raw / length
    k.w = ks.map((ci) => m.coef[ci][k.j])
    k.c = k.w.map((w) => w * k.x)
  }
  const words = ks.map((_, i) => kept.reduce((s, k) => s + k.c[i], 0))
  const icpt = ks.map((ci) => m.intercept[ci])
  const z = words.map((s, i) => s + icpt[i])
  const e = z.map((v) => Math.exp(v))
  const total = e.reduce((a, b) => a + b, 0)
  const p = e.map((v) => v / total)
  return { tokens, pairs, pieces: counts.size, kept, dropped, sumSq, length, words, icpt, z, e, total, p, label: ORDER[p.indexOf(Math.max(...p))] }
}

function Step({ n, title, formula, children }: { n: number; title: string; formula?: ReactNode; children: ReactNode }) {
  return (
    <li className="relative grid grid-cols-[32px_minmax(0,1fr)] gap-x-4 pb-10 last:pb-0">
      <span aria-hidden className="absolute top-8 bottom-0 left-[15.5px] w-px bg-border [li:last-child>&]:hidden" />
      <span className="relative z-10 grid size-8 place-items-center rounded-full border bg-background text-xs font-semibold tabular">{n}</span>
      <div className="grid min-w-0 gap-3 pt-1">
        <h4 className="text-[15px] font-semibold tracking-tight">{title}</h4>
        {formula && <div className="w-fit max-w-full overflow-x-auto rounded-lg border bg-subtle px-3 py-2 font-mono text-[12.5px] leading-relaxed text-foreground">{formula}</div>}
        {children}
      </div>
    </li>
  )
}

const Chip = ({ children, off, dim }: { children: ReactNode; off?: boolean; dim?: boolean }) => (
  <span className={cn("inline-flex h-6 items-center rounded-md border px-1.5 font-mono text-xs",
    off ? "border-dashed text-muted-foreground line-through decoration-bad/60" : dim ? "bg-subtle text-muted-foreground" : "bg-background")}>{children}</span>
)

const Th = ({ children, right }: { children: ReactNode; right?: boolean }) => <th className={cn("px-2 py-1.5 font-normal whitespace-nowrap", right && "text-right")}>{children}</th>
const Td = ({ children, right, strong, className }: { children: ReactNode; right?: boolean; strong?: boolean; className?: string }) => (
  <td className={cn("px-2 py-1.5 whitespace-nowrap", right && "text-right tabular", strong && "font-semibold text-foreground", className)}>{children}</td>
)
const Table = ({ head, children }: { head: ReactNode; children: ReactNode }) => (
  <div className="max-w-full overflow-x-auto rounded-lg border">
    <table className="w-full text-left font-mono text-[12.5px]">
      <thead className="border-b bg-subtle text-muted-foreground">{head}</thead>
      <tbody className="[&_tr]:border-b [&_tr]:border-dashed [&_tr:last-child]:border-0">{children}</tbody>
    </table>
  </div>
)

export function Inspector({ presets, internals, caseBand }: { presets: { label: string; message: Message }[]; internals: Internals; caseBand: Band }) {
  const [model, setModel] = useState<Model | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [text, setText] = useState(presets[0]?.message.text ?? "")
  const [picked, setPicked] = useState<Message | null>(presets[0]?.message ?? null)
  const [focus, setFocus] = useState(0)
  const [truth, setTruth] = useState<Label>("phishing")
  const deferred = useDeferredValue(text)
  const n = internals.n_train

  useEffect(() => { loadModel().then((m) => setModel(m as unknown as Model), (e) => setError(String(e))) }, [])
  const t = useMemo(() => (model ? trace(model, deferred, n) : null), [model, deferred, n])

  if (error) return <p className="text-sm text-bad-ink">Could not load the model ({error}). Serve the site with bun run start.</p>
  if (!t) return <p className="flex items-center gap-2 text-sm text-muted-foreground"><CircleNotchIcon className="size-4 animate-spin" /> Loading the trained baseline…</p>

  const f = t.kept[Math.min(focus, Math.max(0, t.kept.length - 1))]
  const pPh = t.p[0]
  const caseIn = inBand(pPh, caseBand)
  const ourIn = inBand(pPh, RECOMMENDED.band)
  const byCol = [...t.kept].sort((a, b) => a.j - b.j)
  const y = ORDER.map((l) => (l === truth ? 1 : 0))
  const ti = ORDER.indexOf(truth)

  return (
    <div className="grid gap-8">
      <div className="grid gap-3">
        <div className="flex flex-wrap gap-1.5" role="group" aria-label="Example messages">
          {presets.map((p) => (
            <button key={p.message.id} type="button" aria-pressed={picked?.id === p.message.id}
              onClick={() => { setText(p.message.text); setPicked(p.message); setFocus(0); setTruth(p.message.y) }}
              className="rounded-full border px-2.5 py-1 text-xs text-muted-foreground transition-colors hover:text-foreground aria-pressed:border-foreground aria-pressed:bg-foreground aria-pressed:text-background">
              {p.label}
            </button>
          ))}
        </div>
        <label htmlFor="inspect-text" className="sr-only">SMS to trace</label>
        <textarea id="inspect-text" value={text} rows={2} spellCheck={false}
          onChange={(e) => { setText(e.target.value); setPicked(null); setFocus(0) }}
          className="w-full resize-y rounded-xl border bg-background px-3.5 py-2.5 text-[15px] leading-relaxed outline-none focus-visible:ring-3 focus-visible:ring-ring/40" />
        <p className="text-xs text-muted-foreground">Pick a message from our data or type your own. Every number below is computed in your browser from the saved model, step by step, exactly as scikit-learn does it.</p>
      </div>

      <ol className="grid">
        <Step n={1} title="Lowercase it and cut it into tokens">
          <p className="text-sm text-muted-foreground">A token is 2 or more letters or digits in a row. Spaces, dots, colons, dashes and slashes are cut points, and 1-letter words are dropped.</p>
          <div className="flex flex-wrap gap-1">{t.tokens.map((w, i) => <Chip key={i}>{w}</Chip>)}</div>
          <p className="text-xs text-muted-foreground tabular">{t.tokens.length} tokens</p>
        </Step>

        <Step n={2} title="Add word pairs">
          <p className="text-sm text-muted-foreground">Each token joined with the next, so short phrases like &ldquo;claim now&rdquo; count too.</p>
          <div className="flex flex-wrap gap-1">{t.pairs.map((w, i) => <Chip key={i} dim>{w}</Chip>)}</div>
          <p className="text-xs text-muted-foreground tabular">{t.tokens.length} tokens + {t.pairs.length} pairs = {t.tokens.length + t.pairs.length} pieces, {t.pieces} different</p>
        </Step>

        <Step n={3} title="Look each piece up in the dictionary">
          <p className="text-sm text-muted-foreground">
            The dictionary is every piece found in at least 2 of the {int(n)} training SMS: {int(internals.vocabulary)} entries, sorted A to Z and numbered from 0.
            The number is just the piece&apos;s seat, like a roll number: it says which column of the matrix gets the piece&apos;s value, and where its weights are kept.
          </p>
          <div className="grid gap-4 sm:grid-cols-2">
            <div className="grid content-start gap-2">
              <p className="text-xs font-medium">Kept: has a column ({t.kept.length})</p>
              <ul className="grid gap-1">
                {t.kept.map((k) => (
                  <li key={k.g} className="flex items-center justify-between gap-3 rounded-md bg-subtle px-2 py-1 font-mono text-xs">
                    <span>{k.g}{k.count > 1 && <span className="text-muted-foreground"> ×{k.count}</span>}</span>
                    <span className="text-muted-foreground tabular">column {k.j}</span>
                  </li>
                ))}
              </ul>
            </div>
            <div className="grid content-start gap-2">
              <p className="text-xs font-medium">Not in the dictionary: invisible to the model ({t.dropped.length})</p>
              <div className="flex flex-wrap gap-1">{t.dropped.map((w) => <Chip key={w} off>{w}</Chip>)}</div>
            </div>
          </div>
          <p className="text-sm">
            What the model actually reads: <span className="font-mono text-[13px]">{t.kept.filter((k) => !k.g.includes(" ")).flatMap((k) => Array(k.count).fill(k.g)).join(" ") || "nothing"}</span>
          </p>
        </Step>

        <Step n={4} title="TF (term frequency) and IDF (inverse document frequency): how often here, how rare in training"
          formula={<>tf = 1 + ln(count), &nbsp;ln = natural log<br />idf = ln((1 + n) / (1 + df)) + 1, &nbsp;n = {int(n)} training SMS, &nbsp;df (document frequency) = training SMS that contain the piece</>}>
          {t.kept.length > 0 && <>
            <Table head={<tr><Th>piece</Th><Th right>count</Th><Th right>tf</Th><Th right>df</Th><Th right>idf</Th></tr>}>
              {t.kept.map((k, i) => (
                <tr key={k.g} onClick={() => setFocus(i)} className={cn("cursor-pointer hover:bg-subtle", i === focus && "bg-subtle")}>
                  <Td strong={i === focus}>{k.g}</Td><Td right>{k.count}</Td><Td right>{n3(k.tf)}</Td><Td right>{int(k.df)}</Td><Td right>{n3(k.idf)}</Td>
                </tr>
              ))}
            </Table>
            <div className="grid gap-1 font-mono text-[12.5px]">
              <span>tf(&ldquo;{f.g}&rdquo;) = 1 + ln({f.count}) = {n3(f.tf)}</span>
              <span>idf(&ldquo;{f.g}&rdquo;) = ln({int(n + 1)} / {int(f.df + 1)}) + 1 = ln({((n + 1) / (f.df + 1)).toFixed(1)}) + 1 = {n3(f.idf)}</span>
            </div>
            <p className="text-xs text-muted-foreground">Select a row to see its numbers. A word in many training SMS (low idf) says little; a rare one (high idf) says a lot.</p>
          </>}
        </Step>

        <Step n={5} title="Multiply them, then divide by the length"
          formula={<>x = tf × idf ÷ length, &nbsp;length = √(sum of (tf × idf)²) = √{t.sumSq.toFixed(2)} = {t.length.toFixed(3)}</>}>
          <Table head={<tr><Th>piece</Th><Th right>tf × idf</Th><Th right>x</Th><Th>&nbsp;</Th></tr>}>
            {t.kept.map((k) => (
              <tr key={k.g}><Td>{k.g}</Td><Td right>{n3(k.raw)}</Td><Td right strong>{n3(k.x)}</Td>
                <Td className="w-1/3"><span className="block h-1.5 rounded-full bg-muted"><span className="block h-full rounded-full bg-foreground/70" style={{ width: `${k.x * 100}%` }} /></span></Td></tr>
            ))}
          </Table>
          <p className="text-xs text-muted-foreground">After dividing, the squares of x add up to 1, so a long SMS does not score higher just for being long.</p>
        </Step>

        <Step n={6} title="One row of the matrix, stored sparse">
          <p className="text-sm text-muted-foreground">
            The SMS is now one row of {int(internals.vocabulary)} numbers: {t.kept.length} are not zero, {int(internals.vocabulary - t.kept.length)} are zero.
          </p>
          <div className="relative h-12 rounded-lg border bg-subtle" aria-label="Positions of the non-zero columns">
            <span className="absolute inset-x-3 top-1/2 h-px bg-border" />
            {byCol.map((k) => (
              <span key={k.g} title={`column ${k.j}: ${k.g} = ${n3(k.x)}`} className="absolute top-2 bottom-2 w-0.5 rounded-full bg-foreground"
                style={{ left: `calc(12px + (100% - 24px) * ${k.j / internals.vocabulary})`, opacity: 0.35 + k.x * 0.65 }} />
            ))}
            <span className="absolute bottom-0.5 left-3 font-mono text-[10px] text-muted-foreground">0</span>
            <span className="absolute right-3 bottom-0.5 font-mono text-[10px] text-muted-foreground">{internals.vocabulary - 1}</span>
          </div>
          <pre className="max-w-full overflow-x-auto rounded-lg border bg-background px-3 py-2.5 font-mono text-[12px] leading-relaxed">
{`data    = [${byCol.map((k) => k.x.toFixed(3)).join(", ")}]   float64 (64-bit decimal): the values
indices = [${byCol.map((k) => k.j).join(", ")}]   int32 (32-bit whole number): their column numbers
indptr  = [0, ${byCol.length}]   indptr = index pointer, int32: row 0 is data[0 : ${byCol.length}]`}
          </pre>
          <p className="text-sm text-muted-foreground">
            Stack all {int(n)} training SMS and you get {int(n)} × {int(internals.vocabulary)} = {(n * internals.vocabulary / 1e6).toFixed(1)} million cells, only {int(internals.nonzeros)} of them
            non-zero ({(100 * internals.nonzeros / (n * internals.vocabulary)).toFixed(2)}%). Keeping just those three arrays takes {(internals.bytes_sparse / 1e6).toFixed(1)} MB (megabytes) instead of {Math.round(internals.bytes_dense / 1e6)} MB.
          </p>
        </Step>

        <Step n={7} title="Logistic regression scores each box" formula={<>z(box) = intercept(box) + Σ x × w(box)</>}>
          <p className="text-sm text-muted-foreground">Training gave every column one weight per box. A positive weight pushes the SMS towards that box. Each cell is x × w.</p>
          <Table head={<tr><Th>piece</Th><Th right>x</Th>{ORDER.map((l) => <Th key={l} right>{l}</Th>)}</tr>}>
            {t.kept.map((k) => (
              <tr key={k.g}><Td>{k.g}</Td><Td right>{n3(k.x)}</Td>
                {k.c.map((c, i) => <Td key={i} right className={c >= 0 ? "text-foreground" : "text-muted-foreground"}><span title={`w = ${sg(k.w[i])}`}>{sg(c)}</span></Td>)}</tr>
            ))}
            <tr className="bg-subtle"><Td>words total</Td><Td>&nbsp;</Td>{t.words.map((v, i) => <Td key={i} right>{sg(v)}</Td>)}</tr>
            <tr className="bg-subtle"><Td>intercept (starting score)</Td><Td>&nbsp;</Td>{t.icpt.map((v, i) => <Td key={i} right>{sg(v)}</Td>)}</tr>
            <tr className="bg-subtle"><Td strong>z, the score</Td><Td>&nbsp;</Td>{t.z.map((v, i) => <Td key={i} right strong>{sg(v)}</Td>)}</tr>
          </Table>
          <p className="text-xs text-muted-foreground">Hover a cell for its weight w. The intercepts favour &ldquo;legitimate&rdquo; because most training SMS are legitimate: an SMS with no known words starts at 92% legitimate.</p>
        </Step>

        <Step n={8} title="Softmax turns the three scores into probabilities"
          formula={<>p(box) = e^z(box) ÷ (e^z(phishing) + e^z(legitimate) + e^z(promotional))</>}>
          <div className="grid gap-2">
            {ORDER.map((l, i) => (
              <div key={l} className="grid grid-cols-[100px_minmax(0,1fr)_auto] items-center gap-3 text-sm">
                <span className="capitalize">{l}</span>
                <span className="h-2 rounded-full bg-muted"><span className={cn("block h-full rounded-full", l === "phishing" ? "bg-bad" : "bg-foreground/60")} style={{ width: `${t.p[i] * 100}%` }} /></span>
                <span className="font-mono text-xs tabular">e^{sg(t.z[i])} = {n3(t.e[i])} ÷ {n3(t.total)} = <strong className="font-semibold">{n3(t.p[i])}</strong></span>
              </div>
            ))}
          </div>
          <p className="flex flex-wrap items-center gap-2 text-sm">The biggest wins: the baseline says <Verdict label={t.label} />
            {picked && <><span className="text-muted-foreground">· the true box is</span> <Verdict label={picked.y} /> <Outcome truth={picked.y} answer={t.label} /></>}</p>
          <p className="text-xs text-muted-foreground">With only two boxes this is the logistic (sigmoid) function, 1 / (1 + e^−z), which is where the name comes from.</p>
        </Step>

        <Step n={9} title="The cascade reads p(phishing) and decides who answers">
          <ScoreRuler p={pPh} caseBand={caseBand} ourBand={RECOMMENDED.band} />
          <ul className="grid gap-2 text-sm">
            <li><span className="font-medium">Case&apos;s band {caseBand[0].toFixed(2)}–{caseBand[1].toFixed(2)}:</span> {n3(pPh)} is {caseIn ? "inside, so Claude answers" : `outside, so the baseline's "${t.label}" stands`}.</li>
            <li><span className="font-medium">Our band {RECOMMENDED.band[0].toFixed(2)}–{RECOMMENDED.band[1].toFixed(2)}:</span> {n3(pPh)} is {ourIn ? "inside, so Claude answers" : `outside, so the baseline's "${t.label}" stands`}.</li>
          </ul>
          {picked?.hf && (caseIn || ourIn) && (
            <div className="grid gap-1.5 rounded-lg border bg-subtle p-3 text-sm">
              <span className="flex flex-wrap items-center gap-2"><span className="text-muted-foreground">Claude Haiku 5.5 few-shot, recorded answer:</span> <Verdict label={picked.hf[0]} /> <Outcome truth={picked.y} answer={picked.hf[0]} /></span>
              {picked.hf[1] && <span className="text-muted-foreground">&ldquo;{picked.hf[1]}&rdquo;</span>}
            </div>
          )}
        </Step>
      </ol>

      <div className="grid gap-4 rounded-xl border p-4 sm:p-5">
        <div className="grid gap-1">
          <h4 className="text-[15px] font-semibold tracking-tight">If this SMS were a training example, how would training move the weights?</h4>
          <p className="text-sm text-muted-foreground">Training shows the model every labelled SMS, measures how wrong it is, and nudges every weight a little. Pick the true box:</p>
        </div>
        <div className="flex flex-wrap gap-1.5" role="radiogroup" aria-label="True box for the training example">
          {ORDER.map((l) => (
            <button key={l} type="button" role="radio" aria-checked={truth === l} onClick={() => setTruth(l)}
              className="rounded-full border px-2.5 py-1 text-xs capitalize text-muted-foreground transition-colors hover:text-foreground aria-checked:border-foreground aria-checked:bg-foreground aria-checked:text-background">{l}</button>
          ))}
        </div>
        <div className="w-fit max-w-full overflow-x-auto rounded-lg border bg-subtle px-3 py-2 font-mono text-[12.5px] leading-relaxed">
          loss = −ln p({truth}) = −ln {n3(t.p[ti])} = {(-Math.log(t.p[ti])).toFixed(3)} &nbsp;{t.p[ti] > 0.8 ? "(small: already right)" : "(big: wrong, so weights will move)"}<br />
          gradient for weight (box, piece) = (p(box) − y(box)) × x(piece), &nbsp;y = 1 for the true box, 0 for the others
        </div>
        {t.kept.length > 0 && (
          <Table head={<tr><Th>piece</Th>{ORDER.map((l) => <Th key={l} right>{l}</Th>)}</tr>}>
            {t.kept.map((k) => (
              <tr key={k.g}><Td>{k.g}</Td>
                {ORDER.map((_, i) => {
                  const gr = (t.p[i] - y[i]) * k.x
                  return <Td key={i} right className={gr < 0 ? "text-good-ink" : "text-muted-foreground"}>{sg(gr)} {gr < 0 ? "↑" : "↓"}</Td>
                })}</tr>
            ))}
          </Table>
        )}
        <p className="text-xs text-muted-foreground">
          A negative gradient means the weight goes up (↑), a positive one means it goes down (↓). Training adds this up over all {int(n)} SMS, adds a pull towards zero
          (the L2 penalty, on the sum of squared weights) and lets L-BFGS (limited-memory Broyden–Fletcher–Goldfarb–Shanno) step every weight downhill: {internals.n_iter} rounds until the loss stopped falling. Pieces with no column cannot move at all;
          only rebuilding the dictionary, which the weekly retrain does, gives them a weight.
        </p>
      </div>
    </div>
  )
}
