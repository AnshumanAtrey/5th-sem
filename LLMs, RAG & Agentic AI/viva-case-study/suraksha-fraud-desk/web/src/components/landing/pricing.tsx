import { CheckIcon, XIcon } from "@phosphor-icons/react/ssr"
import { cn } from "cn"
import { SimulateButton } from "./simulate-button"
import { f3, inr, ms, pct } from "@/lib/format"
import type { Site } from "@/lib/data"

export function Plans({ site }: { site: Site }) {
  const { plans, opusEverywhere, facts } = site
  return (
    <div className="grid gap-6">
        <div className="grid gap-4 pt-3 md:grid-cols-2 xl:grid-cols-4">
          {plans.map((p) => {
            const dark = "recommended" in p && p.recommended
            return (
              <div key={p.key} className={cn("relative grid content-start gap-6 rounded-2xl border p-6",
                dark ? "border-foreground bg-foreground text-background shadow-xl shadow-foreground/10 xl:-my-3 xl:py-9" : "bg-card")}>
                {dark && <span className="absolute -top-3 left-6 rounded-full bg-haiku px-2.5 py-0.5 text-xs font-semibold text-white">Recommended</span>}
                <div className="grid gap-1.5">
                  <h3 className="text-base font-semibold">{p.name}</h3>
                  <p className={cn("min-h-10 text-sm leading-snug", dark ? "text-background/65" : "text-muted-foreground")}>{p.tagline}</p>
                </div>
                <div className="flex items-baseline gap-1.5">
                  <span className="text-4xl font-semibold tracking-[-0.04em] tabular">{inr(p.bill)}</span>
                  <span className={cn("text-sm", dark ? "text-background/60" : "text-muted-foreground")}>/ month</span>
                </div>
                <div className="grid gap-2">
                  <div className="flex items-baseline justify-between text-sm">
                    <span>Catches <strong className="font-semibold tabular">{pct(p.recall)}</strong> of 2026 scams</span>
                  </div>
                  <div className={cn("h-1.5 rounded-full", dark ? "bg-background/15" : "bg-muted")}>
                    <div className={cn("h-full rounded-full", dark ? "bg-haiku" : "bg-foreground")} style={{ width: `${p.recall * 100}%` }} />
                  </div>
                </div>
                <dl className={cn("grid grid-cols-3 gap-2 border-y py-4 text-center", dark ? "border-background/15" : "")}>
                  {[[f3(p.f1), "old-SMS macro-F1"], [pct(p.share, p.share > 0 && p.share < 0.1 ? 1 : 0), "to Claude"], [ms(p.p95), "p95 time"]].map(([v, l]) => (
                    <div key={l} className="grid gap-0.5">
                      <dd className="text-sm font-semibold tabular">{v}</dd>
                      <dt className={cn("order-first text-[11px]", dark ? "text-background/55" : "text-muted-foreground")}>{l}</dt>
                    </div>
                  ))}
                </dl>
                <ul className="grid gap-2.5 text-sm">
                  {p.points.map(([t, ok]) => (
                    <li key={t} className="flex gap-2.5">
                      {ok ? <CheckIcon weight="bold" className={cn("mt-0.5 size-4 shrink-0", dark ? "text-haiku" : "text-good-ink")} />
                        : <XIcon weight="bold" className={cn("mt-0.5 size-4 shrink-0", dark ? "text-background/45" : "text-bad-ink")} />}
                      <span className={cn(!ok && (dark ? "text-background/60" : "text-muted-foreground"))}>{t}</span>
                    </li>
                  ))}
                </ul>
                <SimulateButton band={p.band} run={p.run} dark={dark} />
              </div>
            )
          })}
        </div>
        <p className="text-sm text-muted-foreground">
          Monthly bills for 2 million reported SMS, from the tokens we actually paid for; recall is on the {facts.scamCount} scams of 2026.
          Opus 5.5 few-shot on every message costs {inr(opusEverywhere.bill)} a month for {pct(opusEverywhere.recall)}. The case paper&apos;s own figure for an LLM (large language model) on everything is {inr(facts.caseLlmMonthly)}. Macro-F1 (the average F1 score of the three boxes) is on the old SMS; p95 time (95th percentile) is how fast 95 of 100 answers come back.
        </p>
    </div>
  )
}
