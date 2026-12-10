// Server-rendered explanations that sit inside the collapsible evidence panels. Every number comes from getSite().
import type { ReactNode } from "react"
import { ArrowRightIcon } from "@phosphor-icons/react/ssr"
import { cn } from "cn"
import { Outcome, Swatch, Verdict } from "@/components/site/bits"
import { CopyPrompt } from "./copy-prompt"
import { f3, inr, int, ms, pct, usd } from "@/lib/format"
import { LLM_KEYS, RUNS, type Label, type RunKey } from "@/lib/runs"
import { cellOf, type Site } from "@/lib/data"

export function Formula({ children }: { children: ReactNode }) {
  return <div className="w-fit max-w-full overflow-x-auto rounded-lg border bg-subtle px-3 py-2 font-mono text-[12.5px] leading-relaxed text-foreground">{children}</div>
}

export function DataTable({ head, rows, highlight = [], className }: { head: ReactNode[]; rows: ReactNode[][]; highlight?: number[]; className?: string }) {
  return (
    <div className={cn("max-w-full overflow-x-auto rounded-lg border", className)}>
      <table className="w-full text-left text-[13px]">
        <thead className="border-b bg-subtle text-muted-foreground">
          <tr>{head.map((h, i) => <th key={i} className={cn("px-3 py-2 font-normal whitespace-nowrap", i > 0 && "text-right")}>{h}</th>)}</tr>
        </thead>
        <tbody>
          {rows.map((r, k) => (
            <tr key={k} className={cn("border-b border-dashed last:border-0", highlight.includes(k) && "bg-subtle font-medium")}>
              {r.map((c, i) => <td key={i} className={cn("px-3 py-2", i > 0 && "text-right tabular whitespace-nowrap")}>{c}</td>)}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

const Note = ({ children }: { children: ReactNode }) => <p className="text-sm leading-relaxed text-muted-foreground">{children}</p>

/** 91.1a: the training loop, with the saved model's own numbers. */
export function TrainingLoop({ site }: { site: Site }) {
  const i = site.internals
  const steps = [
    ["Score", "Run every training SMS through steps 1–8: three probabilities each."],
    ["Measure", "Loss = −ln p(true box): ln = natural log, p = probability. Near 0 when right, large when wrong."],
    ["Blame", "Gradient for each weight = (p(box) − y(box)) × x(piece)."],
    ["Nudge", "L-BFGS (limited-memory Broyden–Fletcher–Goldfarb–Shanno) moves every weight a little downhill, then repeats."],
  ]
  return (
    <div className="grid gap-5">
      <ol className="grid gap-2 sm:grid-cols-4">
        {steps.map(([t, d], k) => (
          <li key={t} className="relative grid content-start gap-1 rounded-lg border bg-background p-3">
            <span className="font-mono text-xs text-muted-foreground">{k + 1}</span>
            <span className="text-sm font-semibold">{t}</span>
            <span className="text-[13px] leading-snug text-muted-foreground">{d}</span>
          </li>
        ))}
      </ol>
      <Formula>
        total loss = Σ over {int(i.n_train)} SMS of −ln p(true box) &nbsp;+&nbsp; ½ × Σ w² ÷ C &nbsp;&nbsp;(C = {i.logreg.C}, the L2 (sum of squared weights) penalty keeps them small)<br />
        start: all {int(3 * i.vocabulary)} weights = 0, so every SMS gets ⅓, ⅓, ⅓ &nbsp;→&nbsp; stopped after {i.n_iter} rounds, average loss {i.train_loss.toFixed(3)}
      </Formula>
      <Note>
        That is 3 boxes × {int(i.vocabulary)} columns = {int(3 * i.vocabulary)} weights, plus 3 intercepts. Training only moves weights: the dictionary and the IDF (inverse document frequency) values are fixed first,
        from the training text. {pct(i.label_counts.legitimate / i.n_train)} of the training SMS are legitimate, so the intercepts settle on
        &ldquo;legitimate&rdquo;: an SMS with no known words gets {pct(i.default_proba.legitimate)} legitimate, {pct(i.default_proba.phishing, 1)} phishing.
      </Note>
    </div>
  )
}

/** 91.1a: which TF-IDF and which logistic regression, read off the saved model, and how each part is stored. */
export function SettingsTable({ site }: { site: Site }) {
  const i = site.internals
  const v = i.vectorizer
  const l = i.logreg
  return (
    <div className="grid gap-6">
      <DataTable head={["TF-IDF (term frequency–inverse document frequency) choice", "Ours", "Options"]} rows={[
        ["Text", v.lowercase ? "lowercased" : "as written", "lowercase or not"],
        ["Token", <span key="t" className="font-mono text-xs">{v.token_pattern}</span>, "2+ letters or digits; or a custom pattern"],
        ["Pieces", `words and word pairs (${v.ngram_range.join("–")} grams)`, "words · pairs · triples · characters"],
        ["Dictionary", `in ≥ ${v.min_df} training SMS: ${int(i.vocabulary)} (${int(i.unigrams)} words + ${int(i.bigrams)} pairs)`, "min_df / max_df (minimum / maximum document frequency), max_features, stop words"],
        ["TF (term frequency)", v.sublinear_tf ? "1 + ln(count)" : "count", "raw count · 1 + ln(count) · yes/no"],
        ["IDF (inverse document frequency)", v.smooth_idf ? "ln((1 + n) / (1 + df)) + 1, ln = natural log, df = document frequency" : "ln(n / df) + 1", "smooth or not, or none"],
        ["Row length", `${v.norm.toUpperCase()} (divide by the square root of the sum of squares)`, "L2 · L1 (divide by the sum of absolute values) · none"],
      ]} />
      <DataTable head={["Logistic regression choice", "Ours", "Options"]} rows={[
        ["Three boxes", i.multinomial ? "multinomial: one softmax over all three" : "one-vs-rest", "binary sigmoid (2 boxes) · one-vs-rest · multinomial"],
        ["Penalty", `${l.penalty.toUpperCase()} (sum of squared weights)`, "none · L1 (lasso: sum of absolute weights) · L2 (ridge) · elastic-net (both)"],
        ["Strength", `C = ${l.C}`, "smaller C = stronger penalty"],
        ["Solver", `${l.solver}${l.solver === "lbfgs" ? " (limited-memory Broyden–Fletcher–Goldfarb–Shanno)" : ""}, ${i.n_iter} of max ${int(l.max_iter)} rounds`, "lbfgs · liblinear · newton-cg · newton-cholesky · sag · saga"],
        ["Class weights", l.class_weight ?? "none (every SMS counts once)", "none · balanced"],
        ["Intercept", l.fit_intercept ? "yes" : "no", "yes · no"],
      ]} />
      <DataTable head={["Stored as", "Python type", "Shape"]} rows={[
        [<span key="v" className="font-mono text-xs">vocabulary_</span>, "dict[str, int]: piece → column", `${int(i.vocabulary)} keys`],
        [<span key="i" className="font-mono text-xs">idf_</span>, "numpy float64 (64-bit decimal) array", `(${i.vocabulary},)`],
        [<span key="x" className="font-mono text-xs">X</span>, "scipy CSR (compressed sparse row) matrix, float64", `(${int(i.n_train)}, ${i.vocabulary})`],
        [<span key="c" className="font-mono text-xs">coef_</span>, "numpy float64 array", `(3, ${i.vocabulary})`],
        [<span key="b" className="font-mono text-xs">intercept_</span>, "numpy float64 array", "(3,)"],
        [<span key="p" className="font-mono text-xs">predict_proba</span>, "numpy float64 array", "(n SMS, 3), rows add to 1"],
      ]} />
      <Note>All of it is saved in models/tfidf_logreg.joblib. The page uses the same numbers, exported to public/data/baseline_model.json. Multinomial was checked: softmax of the three scores equals predict_proba.</Note>
    </div>
  )
}

/** 91.1b: what the baseline can see in a message, against what Claude answered. */
export function TwoReaders({ site }: { site: Site }) {
  return (
    <div className="grid gap-4">
      {site.readers.map(({ message: m, seen, unseen }) => (
        <div key={m.id} className="grid gap-4 rounded-xl border p-4">
          <p className="text-[15px] leading-relaxed">{m.text}</p>
          <div className="grid gap-4 md:grid-cols-2">
            <div className="grid content-start gap-2">
              <span className="flex items-center gap-2 text-xs font-medium"><Swatch run="lr" /> TF-IDF (term frequency–inverse document frequency) + logistic regression sees</span>
              <div className="flex flex-wrap gap-1">
                {seen.map((w, k) => <span key={k} className="rounded-md border bg-background px-1.5 py-0.5 font-mono text-xs">{w}</span>)}
                {unseen.map((w, k) => <span key={`u${k}`} className="rounded-md border border-dashed px-1.5 py-0.5 font-mono text-xs text-muted-foreground line-through decoration-bad/60">{w}</span>)}
              </div>
              <span className="flex flex-wrap items-center gap-2 text-xs text-muted-foreground">p(phishing) {f3(m.p[0])} → <Verdict label={m.lr} /> <Outcome truth={m.y} answer={m.lr} /></span>
            </div>
            <div className="grid content-start gap-2">
              {(["hf", "of"] as const).map((k) => m[k] && (
                <div key={k} className="grid gap-1">
                  <span className="flex flex-wrap items-center gap-2 text-xs font-medium"><Swatch run={k} /> {RUNS[k].label}: <Verdict label={m[k]![0]} /> <Outcome truth={m.y} answer={m[k]![0]} /></span>
                  {m[k]![1] && <span className="text-[13px] text-muted-foreground">&ldquo;{m[k]![1]}&rdquo;</span>}
                </div>
              ))}
            </div>
          </div>
        </div>
      ))}
      <Note>Struck-through words are outside the baseline&apos;s dictionary, so they count as nothing. Claude reads the whole sentence, including the Hinglish, and explains itself in words.</Note>
    </div>
  )
}

/** 91.1b: the exact prompt and what running it cost. */
export function PromptBox({ site }: { site: Site }) {
  const f = site.facts
  return (
    <div className="grid gap-4">
      <Note>
        Zero-shot sends only these definitions. Few-shot adds 12 labelled training SMS (4 per box) under them. The model&apos;s weights never change: the examples are re-sent with every
        message and prompt-cached. {int(f.calls)} calls, {f.errors} failed, {usd(f.spendUsd)} in total (about {inr(f.spendInr)}). Output is forced to a JSON (JavaScript Object Notation) schema with the three boxes, and each SMS is fenced in tags as data.
      </Note>
      <div className="relative rounded-xl border bg-subtle p-4">
        <div className="absolute top-3 right-3"><CopyPrompt text={site.prompt} /></div>
        <pre className="max-h-72 overflow-auto pr-24 font-mono text-xs leading-relaxed whitespace-pre-wrap">{site.prompt}</pre>
      </div>
    </div>
  )
}

/** 91.2a: the case's precision and recall, turned into F1 for every class and model. */
export function CaseF1({ site }: { site: Site }) {
  const t = site.casePaper.table
  const f1 = (p: number, r: number) => (2 * p * r) / (p + r)
  const order: Label[] = ["phishing", "legitimate", "promotional"]
  return (
    <DataTable head={["Model (case paper)", ...order.map((l) => `${l[0].toUpperCase()}${l.slice(1)}  P / R → F1`), "Macro-F1"]}
      rows={Object.entries(t).map(([model, row]) => [model,
        ...order.map((l) => <span key={l}>{row[l][0].toFixed(2)} / {row[l][1].toFixed(2)} → <strong className="font-semibold">{f3(f1(row[l][0], row[l][1]))}</strong></span>),
        <strong key="m" className="font-semibold">{f3(order.reduce((s, l) => s + f1(row[l][0], row[l][1]), 0) / 3)}</strong>])} />
  )
}

/** 91.2: precision, recall and F1 from a confusion matrix, in plain words. */
export function MetricsPrimer() {
  const cell = "grid place-items-center rounded-lg border p-3 text-center text-[13px]"
  return (
    <div className="grid gap-5 md:grid-cols-[minmax(0,1fr)_minmax(0,1.2fr)]">
      <div className="grid grid-cols-[96px_1fr_1fr] gap-1.5 text-xs">
        <span />
        <span className="pb-1 text-center text-muted-foreground">Model says phishing</span>
        <span className="pb-1 text-center text-muted-foreground">Model says not</span>
        <span className="self-center text-muted-foreground">Really phishing</span>
        <span className={cn(cell, "bg-good/10")}><strong>TP (true positive)</strong>caught</span>
        <span className={cn(cell, "bg-bad/10")}><strong>FN (false negative)</strong>missed</span>
        <span className="self-center text-muted-foreground">Really not</span>
        <span className={cn(cell, "bg-bad/10")}><strong>FP (false positive)</strong>false alarm</span>
        <span className={cn(cell)}><strong>TN (true negative)</strong>rightly ignored</span>
      </div>
      <div className="grid content-start gap-2">
        <Formula>Precision = TP ÷ (TP + FP) &nbsp;of everything flagged, how much was really phishing</Formula>
        <Formula>Recall = TP ÷ (TP + FN) &nbsp;&nbsp;&nbsp;of all real phishing, how much was caught</Formula>
        <Formula>F1 = 2 × P × R ÷ (P + R) &nbsp;&nbsp;P = precision, R = recall: their balance (harmonic mean)</Formula>
        <Formula>Macro-F1 (macro-averaged F1) = (F1 phishing + F1 legitimate + F1 promotional) ÷ 3</Formula>
        <Note>Each box is scored the same way, treating it as &ldquo;the&rdquo; class and the other two as &ldquo;not&rdquo;.</Note>
      </div>
    </div>
  )
}

/** 91.2b: our five classifiers ranked on our messages. */
export function MeasuredRanking({ site }: { site: Site }) {
  const keys: RunKey[] = ["lr", ...LLM_KEYS]
  const rows = keys.map((k) => ({ k, macro: site.results.test[k].macro, recall: site.results.new_scam[k].perClass.find((c) => c.label === "phishing")!.recall }))
    .sort((a, b) => b.macro - a.macro)
  return (
    <div className="grid gap-4">
      <DataTable head={["Rank", "Model", "Macro-F1, old SMS", "Recall, 2026 scams"]}
        rows={rows.map((r, i) => [`${i + 1}`, <span key="n" className="inline-flex items-center gap-2"><Swatch run={r.k} />{RUNS[r.k].label}</span>, f3(r.macro), pct(r.recall)])}
        highlight={[rows.findIndex((r) => r.k === "lr")]} />
      <Note>On {int(site.facts.testCount)} old SMS the gap between first and last is {f3(rows[0].macro - rows[rows.length - 1].macro)}. On the {site.facts.scamCount} scams of 2026 it is the difference between {pct(site.facts.lrNewRecall)} and {pct(site.facts.minLlmNewRecall)} or more.</Note>
    </div>
  )
}

/** 91.3a: what each run cost, from the tokens actually billed. */
export function BillsTable({ site }: { site: Site }) {
  const f = site.facts
  return (
    <div className="grid gap-4">
      <DataTable head={["Model", "₹ per million", "₹ per month (2 million SMS)", "p95 (95th percentile) latency", "2026 scams caught"]} rows={[
        [<span key="lr" className="inline-flex items-center gap-2"><Swatch run="lr" />{RUNS.lr.label}</span>, inr(site.settings.lr_inr_per_million), inr(f.lrMonthly), ms(f.lrP95), pct(f.lrNewRecall)],
        ...LLM_KEYS.map((k) => [<span key={k} className="inline-flex items-center gap-2"><Swatch run={k} />{RUNS[k].label}</span>,
          inr(site.usage[k].inr_per_million), inr(site.usage[k].inr_per_month), ms(site.usage[k].p95_ms),
          pct(site.results.new_scam[k].perClass.find((c) => c.label === "phishing")!.recall)]),
      ]} />
      <Note>Anthropic list prices with the system prompt cached, converted at ₹{site.settings.usd_inr} per US dollar. The baseline uses the case&apos;s ₹{site.settings.lr_inr_per_million} per million CPU (central processing unit) figure. Latency is in ms (milliseconds) or s (seconds).</Note>
    </div>
  )
}

/** 91.4b: the band sweep with Claude Haiku 5.5 few-shot inside. */
export function SweepTable({ site }: { site: Site }) {
  const hf = site.sweep.filter((r) => r.llm.startsWith("haiku") && r.llm.endsWith("few-shot"))
  const bands = [...new Set(hf.map((r) => r.band))]
  return (
    <DataTable head={["Band sent to Claude", "Share of old traffic", "Old-SMS macro-F1", "2026 scams caught", "₹ per month"]}
      highlight={[bands.indexOf("0.05-0.8")]}
      rows={bands.map((b) => {
        const old = hf.find((r) => r.band === b && r.set === "test")!
        const fresh = hf.find((r) => r.band === b && r.set === "new_scam")!
        return [b.replace("-", "–"), pct(old.share_to_llm, 1), f3(old.macro_F1), pct(fresh.phishing_recall), inr(old.inr_per_month)]
      })} />
  )
}

/** 91.4c: the weekly retrain loop, and what wrong labels do to it. */
export function RetrainFlow({ site }: { site: Site }) {
  const g = site.retrain
  const stages = [
    ["Week 1", "New SMS go through the cascade. Claude labels the ones it is sent, with a reason."],
    ["Weekend", "Training data = old SMS + the new SMS with Claude's labels, each new one weighted 10×. Re-fit TF-IDF (new words like upi, karein get columns), then re-fit the weights."],
    ["Week 2", "The retrained baseline scores the next week's SMS on its own."],
  ]
  return (
    <div className="grid gap-5">
      <ol className="grid gap-2 md:grid-cols-[1fr_auto_1.4fr_auto_1fr] md:items-stretch">
        {stages.map(([t, d], k) => [
          <li key={t} className="grid content-start gap-1 rounded-lg border bg-background p-3">
            <span className="text-sm font-semibold">{t}</span><span className="text-[13px] leading-snug text-muted-foreground">{d}</span>
          </li>,
          k < stages.length - 1 && <ArrowRightIcon key={`a${k}`} aria-hidden className="hidden size-4 self-center text-muted-foreground md:block" />,
        ])}
      </ol>
      <DataTable head={["Retrain, teacher = Claude Haiku 5.5 few-shot", "2026 scams caught in week 2", "Old-SMS macro-F1"]} highlight={[2]} rows={[
        ["Before retraining", pct(g.before.recall_mean), f3(g.before.f1_mean)],
        ["Claude's labels, new SMS weighted 1×", pct(cellOf(g, 1, 0).recall_mean), f3(cellOf(g, 1, 0).f1_mean)],
        ["Claude's labels, weighted 10×", pct(cellOf(g, 10, 0).recall_mean), f3(cellOf(g, 10, 0).f1_mean)],
        ["25% of Claude's phishing labels wrong, 10×", pct(cellOf(g, 10, 0.25).recall_mean), f3(cellOf(g, 10, 0.25).f1_mean)],
        ["50% wrong, 10×", pct(cellOf(g, 10, 0.5).recall_mean), f3(cellOf(g, 10, 0.5).f1_mean)],
      ]} />
      <Note>
        Weight 10 means each new SMS counts ten times in the loss; without it, a few dozen new messages drown in {int(site.facts.trainCount)} old ones. Wrong teacher labels
        erase the gain almost one for one, while old-SMS macro-F1 barely moves, so a regression test on old data would not notice. Mean of {g.seeds} random week splits.
      </Note>
    </div>
  )
}

// the pipeline's variant names use short forms; the table shows each with its long form in brackets
const LONG_FORMS: [string, string][] = [
  ["word 1-2 grams, softmax LR, L2, C=1", "single words and word pairs, softmax LR (logistic regression), L2 penalty (sum of squared weights), C = 1"],
  ["L1 penalty", "L1 penalty (sum of absolute weights)"],
  ["Character 2-5 grams", "Character 2–5 grams (runs of 2 to 5 letters)"],
  ["(not LR)", "(not LR, logistic regression)"],
  ["Linear SVM (not LR,", "Linear SVM (support vector machine; not logistic regression,"],
]
const longForms = (v: string) => LONG_FORMS.reduce((t, [a, b]) => t.replace(a, b), v)

/** 91.5: would a better-tuned classical model change the choice? */
export function Alternatives({ site }: { site: Site }) {
  const rows = site.alternatives
  const cv = rows.findIndex((r) => r.variant.startsWith("Class weights and C"))
  const best = rows[cv]
  const ours = rows[0]
  const nb = rows.find((r) => r.variant.startsWith("Complement"))
  const char = rows.find((r) => r.variant.startsWith("Character"))
  const flags = rows.find((r) => r.variant.startsWith("Words + link"))
  const dash = (v: number | null, f: (x: number) => string) => (v === null ? "–" : f(v))
  return (
    <div className="grid gap-5">
      <DataTable highlight={[0, cv]}
        head={["Variant (fitted on the training SMS only)", "Old-SMS macro-F1", "2026 scams caught alone", "Normal chats flagged", "Scams scored < 0.2", "Case's cascade catches"]}
        rows={rows.map((r) => [longForms(r.variant), f3(r.old_macro_F1), `${r.new_caught} / ${r.new_scams}`, `${r.new_false_alarms} / ${r.new_normal}`,
          dash(r.new_below_band, (x) => `${x}`), dash(r.cascade_caught, (x) => `${x} / ${r.new_scams}`)])} />
      <ul className="grid gap-2 text-sm leading-relaxed text-muted-foreground [&_strong]:font-medium [&_strong]:text-foreground">
        <li><strong>One default we kept costs the most: class weights.</strong> Cross-validation on the training data alone picks balanced weights with C = 3:
          macro-F1 {f3(ours.old_macro_F1)} → {f3(best.old_macro_F1)}, 2026 scams {ours.new_caught} → {best.new_caught} of {best.new_scams}, at the price of {best.new_false_alarms} normal chats flagged.</li>
        {char && <li><strong>Character n-grams do not help on 2026 scams</strong> ({char.new_caught} / {char.new_scams}): the new scams use different words, not misspellings of old ones.</li>}
        {flags && <li><strong>Link, number and money flags help logistic regression most</strong> ({flags.new_caught} / {flags.new_scams}): a scam in any language carries one.</li>}
        {nb && <li><strong>Naive Bayes catches {nb.new_caught} alone</strong> but flags {nb.new_false_alarms} of the {nb.new_normal} normal Hinglish chats.</li>}
        <li><strong>None comes near Claude&apos;s {pct(site.facts.minLlmNewRecall)} or more.</strong> A bag-of-words model can only score words it has seen, so the choice holds: classical model first, LLM for the uncertain slice, weekly retrain.</li>
      </ul>
    </div>
  )
}

export function Bullets({ items, tone }: { items: ReactNode[]; tone: "lr" | "llm" }) {
  return (
    <ol className="grid gap-2">
      {items.map((it, k) => (
        <li key={k} className="grid grid-cols-[24px_1fr] gap-2">
          <span className={cn("grid size-6 place-items-center rounded-full text-xs font-semibold text-white", tone === "lr" ? "bg-lr" : "bg-haiku")}>{k + 1}</span>
          <span>{it}</span>
        </li>
      ))}
    </ol>
  )
}
