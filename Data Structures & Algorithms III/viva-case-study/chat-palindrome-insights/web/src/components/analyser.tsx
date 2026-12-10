"use client"

import { useMemo, useState } from "react"
import { analyse } from "@/lib/palindrome"
import { Highlight } from "@/components/highlight"

const RULES = [
  { rule: "letters", title: "Letters rule (default)", note: "letters and digits only, case ignored; spaces, punctuation and emoji skipped" },
  { rule: "exact", title: "Exact rule", note: "every character counts, exactly as typed" },
] as const

/** Type any message: its longest palindrome under both rules, with start and end in the original message. */
export function Analyser({ presets }: { presets: string[] }) {
  const [text, setText] = useState(presets[0] ?? "")
  const results = useMemo(() => RULES.map((r) => ({ ...r, out: analyse(text, r.rule) })), [text])

  return (
    <div className="frame grid gap-5 p-5 text-left sm:p-6">
      <div className="grid gap-2">
        <label htmlFor="message" className="text-sm font-medium">Type a chat message</label>
        <textarea id="message" value={text} maxLength={600} rows={2} onChange={(e) => setText(e.target.value)}
          className="w-full resize-y rounded-lg border bg-background px-3 py-2.5 text-[15px] outline-none focus-visible:ring-3 focus-visible:ring-ring/40" />
        <div className="flex flex-wrap gap-1.5">
          {presets.slice(0, 10).map((p) => (
            <button key={p} type="button" onClick={() => setText(p)}
              className="max-w-[16rem] truncate rounded-full border bg-background px-2.5 py-1 text-xs text-muted-foreground transition-colors hover:bg-muted hover:text-foreground">
              {p}
            </button>
          ))}
        </div>
      </div>
      <div className="grid gap-3 md:grid-cols-2">
        {results.map(({ rule, title, note, out }) => (
          <div key={rule} className="grid content-start gap-3 rounded-xl border bg-subtle p-4">
            <div className="grid gap-0.5">
              <span className="text-sm font-medium">{title}</span>
              <span className="text-xs text-muted-foreground">{note}</span>
            </div>
            <p className="text-[15px] leading-relaxed"><Highlight text={text} start={out.start} end={out.end} /></p>
            <dl className="grid grid-cols-3 gap-2 text-center">
              {[["start", out.start], ["end", out.end], ["compared", out.letters]].map(([k, v]) => (
                <div key={k} className="rounded-lg border bg-background px-2 py-1.5">
                  <dt className="text-[11px] text-muted-foreground">{k}</dt>
                  <dd className="font-mono text-sm font-semibold tabular">{v}</dd>
                </div>
              ))}
            </dl>
            <p className="text-xs text-muted-foreground">
              {out.start < 0 ? "No characters to compare, so no palindrome (start = end = −1)."
                : <>Compared as <code className="rounded bg-background px-1 font-mono text-foreground">{out.compared}</code>, which reads the same both ways.</>}
            </p>
          </div>
        ))}
      </div>
    </div>
  )
}
