"use client"

import { useDeferredValue, useEffect, useMemo, useState } from "react"
import { motion } from "motion/react"
import { FlaskIcon, CircleNotchIcon } from "@phosphor-icons/react/ssr"
import { cn } from "cn"
import { Verdict } from "@/components/site/bits"
import { ScoreRuler } from "./score-ruler"
import { createModel, predict, tokenize } from "@/lib/ml/tfidf.js"
import { inBand } from "@/lib/cascade"
import { pct } from "@/lib/format"
import { LABELS, LLM_KEYS, RECOMMENDED, RUNS, type Band, type Label, type Message } from "@/lib/runs"

type Model = { classes: Label[]; index: Map<string, number> }
type Prediction = { proba: Record<Label, number>; label: Label; feats: { term: string; push: number }[] }

let modelPromise: Promise<Model> | null = null
export const loadModel = () => (modelPromise ??= fetch("/data/baseline_model.json").then((r) => {
  if (!r.ok) throw new Error(`HTTP ${r.status}`)
  return r.json()
}).then((j) => createModel(j) as Model))

/** Scores any text with the trained baseline, in the browser, word by word. */
export function Scorer({ presets, caseBand }: { presets: { label: string; message: Message }[]; caseBand: Band }) {
  const [model, setModel] = useState<Model | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [text, setText] = useState(presets[0]?.message.text ?? "")
  const deferred = useDeferredValue(text)

  useEffect(() => { loadModel().then(setModel, (e) => setError(String(e))) }, [])

  const res = useMemo(() => (model && deferred.trim() ? (predict(model, deferred) as unknown as Prediction) : null), [model, deferred])
  const known = presets.find((p) => p.message.text === text)?.message
  const p = res?.proba.phishing ?? null

  const chips = useMemo(() => {
    if (!model || !res) return []
    const push = new Map(res.feats.filter((f) => !f.term.includes(" ")).map((f) => [f.term, f.push]))
    const max = Math.max(0.15, ...[...push.values()].map(Math.abs))
    return (tokenize(deferred) as string[]).slice(0, 80).map((t, k) => {
      if (!model.index.has(t)) return { k, t, kind: "unknown" as const, a: 0, v: 0 }
      const v = push.get(t) ?? 0
      return { k, t, kind: v >= 0 ? ("up" as const) : ("down" as const), a: Math.min(1, Math.abs(v) / max), v }
    })
  }, [model, res, deferred])

  return (
    <div className="frame grid overflow-hidden lg:grid-cols-[1fr_1.1fr]">
      <div className="grid content-start gap-4 border-b p-6 lg:border-r lg:border-b-0">
        <div className="flex items-center gap-2">
          <span className="grid size-7 place-items-center rounded-lg bg-muted"><FlaskIcon className="size-4" /></span>
          <h3 className="text-[15px] font-semibold tracking-tight">Score any SMS with the trained baseline</h3>
        </div>
        <label htmlFor="scorer-text" className="sr-only">Message to score</label>
        <textarea id="scorer-text" value={text} onChange={(e) => setText(e.target.value)} rows={5} spellCheck={false}
          placeholder="Paste or type an SMS…"
          className="w-full resize-y rounded-xl border bg-subtle px-4 py-3 text-[15px] leading-relaxed outline-none transition-shadow focus:border-foreground/30 focus:bg-background focus:ring-4 focus:ring-foreground/5" />
        <div className="flex flex-wrap gap-1.5" role="group" aria-label="Example messages">
          {presets.map((pr) => (
            <button key={pr.message.id} type="button" aria-pressed={pr.message.text === text} onClick={() => setText(pr.message.text)}
              className="rounded-full border px-3 py-1 text-xs text-muted-foreground transition-colors hover:border-foreground/30 hover:text-foreground aria-pressed:border-foreground aria-pressed:bg-foreground aria-pressed:text-background">
              {pr.label}
            </button>
          ))}
        </div>
        <p className="text-xs leading-relaxed text-muted-foreground">
          The same weights as the Python model, checked against sklearn on all 1,282 messages. Claude is not called from this page;
          for the examples, its recorded answers appear on the right.
        </p>
      </div>

      <div className="grid content-start gap-6 p-6" aria-live="polite">
        {error ? (
          <p className="text-sm text-bad-ink">Could not load the model ({error}). Serve the site with <code>bun run start</code>.</p>
        ) : !model ? (
          <p className="inline-flex items-center gap-2 text-sm text-muted-foreground"><CircleNotchIcon className="size-4 animate-spin" /> Loading the model…</p>
        ) : (
          <>
            <div className="grid gap-2.5">
              {LABELS.map((c) => {
                const v = res ? res.proba[c] : 0
                return (
                  <div key={c} className="grid grid-cols-[124px_1fr_52px] items-center gap-3">
                    <Verdict label={c} className={cn("w-fit", res?.label !== c && "opacity-60")} />
                    <span className="h-2 overflow-hidden rounded-full bg-muted">
                      <motion.span className={cn("block h-full rounded-full", c === "phishing" ? "bg-bad" : "bg-foreground/70")}
                        initial={false} animate={{ width: `${v * 100}%` }} transition={{ type: "spring", stiffness: 160, damping: 24 }} />
                    </span>
                    <span className="text-right text-sm font-medium tabular">{res ? pct(v, 1) : "–"}</span>
                  </div>
                )
              })}
            </div>

            <div className="grid gap-2">
              <span className="text-xs font-medium text-muted-foreground">Where the phishing score falls</span>
              <ScoreRuler p={p} caseBand={caseBand} ourBand={RECOMMENDED.band} />
              {p !== null && (
                <p className="text-sm leading-relaxed">
                  <span className="font-semibold tabular">Score {p.toFixed(3)}.</span>{" "}
                  Case&apos;s band: {inBand(p, caseBand) ? "sent to Claude" : `the baseline decides (${res!.label})`}.
                  Our band: {inBand(p, RECOMMENDED.band) ? <span className="font-medium text-haiku">sent to Claude</span> : `the baseline decides (${res!.label})`}.
                </p>
              )}
            </div>

            <div className="grid gap-2.5">
              <span className="text-xs font-medium text-muted-foreground">Each word&apos;s push on the phishing score</span>
              <div className="flex flex-wrap gap-1.5">
                {chips.map((c) => (
                  <span key={`${c.k}-${c.t}`} title={c.kind === "unknown" ? "Not in the vocabulary: no weight" : `${c.v >= 0 ? "+" : ""}${c.v.toFixed(3)} towards phishing`}
                    className={cn("rounded-md px-1.5 py-0.5 font-mono text-xs",
                      c.kind === "unknown" && "border border-dashed text-muted-foreground line-through decoration-foreground/30",
                      c.kind === "up" && (c.a > 0.55 ? "text-white" : "text-bad-ink"),
                      c.kind === "down" && (c.a > 0.55 ? "text-white" : "text-[#1757ac]"))}
                    style={c.kind === "up" ? { background: `rgb(220 60 61 / ${0.1 + c.a * 0.85})` } : c.kind === "down" ? { background: `rgb(37 125 224 / ${0.1 + c.a * 0.85})` } : undefined}>
                    {c.t}
                  </span>
                ))}
              </div>
              <div className="flex flex-wrap gap-x-4 gap-y-1 text-[11px] text-muted-foreground">
                <span className="inline-flex items-center gap-1.5"><span className="size-2.5 rounded-sm bg-bad" />towards phishing</span>
                <span className="inline-flex items-center gap-1.5"><span className="size-2.5 rounded-sm bg-lr" />away from phishing</span>
                <span className="inline-flex items-center gap-1.5"><span className="size-2.5 rounded-sm border border-dashed border-foreground/40" />unknown word, adds nothing</span>
              </div>
            </div>

            {known && (
              <div className="grid gap-2 rounded-xl bg-subtle p-4">
                <span className="text-xs font-medium text-muted-foreground">Claude&apos;s recorded answers (true box: {known.y})</span>
                {LLM_KEYS.filter((k) => known[k]).map((k) => (
                  <div key={k} className="grid gap-1 text-[13px] sm:grid-cols-[132px_auto_1fr] sm:items-center sm:gap-3">
                    <span className="text-muted-foreground">{RUNS[k].label}</span>
                    <Verdict label={known[k]![0]} className="w-fit" />
                    <span className="text-muted-foreground">{known[k]![1]}</span>
                  </div>
                ))}
              </div>
            )}
          </>
        )}
      </div>
    </div>
  )
}
