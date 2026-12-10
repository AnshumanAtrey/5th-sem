import { ScoreDistChart } from "./score-dist-chart"
import { pct } from "@/lib/format"
import type { Site } from "@/lib/data"

function Meter({ label, value, strong }: { label: string; value: number; strong?: boolean }) {
  return (
    <div className="grid gap-2">
      <div className="flex items-baseline justify-between text-sm">
        <span className={strong ? "font-medium" : "text-muted-foreground"}>{label}</span>
        <span className="font-semibold tabular">{pct(value)}</span>
      </div>
      <div className="h-2 rounded-full bg-muted">
        <div className={`h-full rounded-full ${strong ? "bg-foreground" : "bg-foreground/25"}`} style={{ width: `${value * 100}%` }} />
      </div>
    </div>
  )
}

function WordBars({ items, max }: { items: { word: string; push: number | null; n?: number }[]; max: number }) {
  return (
    <ul className="grid gap-1.5">
      {items.map((it) => (
        <li key={it.word} className="grid grid-cols-[88px_1fr_44px] items-center gap-3 text-[13px]">
          <span className="truncate font-mono text-xs">{it.word}</span>
          {it.push === null ? (
            <span className="text-xs text-muted-foreground">not in the vocabulary</span>
          ) : (
            <span className="h-2 rounded-full bg-muted">
              <span className="block h-full rounded-full bg-bad/80" style={{ width: `${Math.max(2, (Math.max(0, it.push) / max) * 100)}%` }} />
            </span>
          )}
          <span className="text-right text-xs text-muted-foreground tabular">{it.push === null ? "0" : `${it.push >= 0 ? "+" : "−"}${Math.abs(it.push).toFixed(2)}`}</span>
        </li>
      ))}
    </ul>
  )
}

export function ScoreDistPanel({ site }: { site: Site }) {
  const { facts: f, bins, settings } = site
  return (
    <div className="grid gap-4">
      <p className="text-sm text-muted-foreground">Share of each set per phishing-score bucket (0.0 means 0.0 to 0.1, and so on). Old phishing SMS pile up near 1; {pct(f.below02 / f.scamCount)} of 2026 scams sit below 0.2, where the case&apos;s band never looks.</p>
      <ScoreDistChart bins={bins} caseBand={settings.case_band} />
    </div>
  )
}

export function UnknownWordsPanel({ site }: { site: Site }) {
  const f = site.facts
  return (
    <div className="grid gap-5 sm:max-w-xl">
      <Meter label="Words in 2026 scams it does not know" value={f.unknownNew} strong />
      <Meter label="Words in old scams it does not know" value={f.unknownOld} />
      <p className="text-sm leading-relaxed text-muted-foreground">
        A word outside the dictionary has no column, so it adds nothing to any score. Aapka, turant, karein, warna, upi: the words that carry the meaning in a 2026 scam are exactly the ones it cannot see.
      </p>
    </div>
  )
}

export function WordListsPanel({ site }: { site: Site }) {
  const { learned, said } = site
  const max = Math.max(...[...learned, ...said].map((w) => Math.abs(w.push ?? 0)))
  return (
    <div className="grid gap-4">
      <p className="text-sm text-muted-foreground">Push on the phishing score: the word&apos;s phishing weight minus the mean of its other two weights.</p>
      <div className="grid gap-8 sm:grid-cols-2">
        <div className="grid content-start gap-3">
          <p className="text-xs font-medium text-muted-foreground">Its 10 strongest phishing words</p>
          <WordBars items={learned} max={max} />
        </div>
        <div className="grid content-start gap-3">
          <p className="text-xs font-medium text-muted-foreground">The words in the most 2026 scams</p>
          <WordBars items={said} max={max} />
        </div>
      </div>
    </div>
  )
}
