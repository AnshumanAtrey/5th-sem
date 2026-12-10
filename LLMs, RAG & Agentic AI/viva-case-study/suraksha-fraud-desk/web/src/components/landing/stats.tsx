import { AnimatedNumber } from "@/components/site/animated-number"
import { int, usd } from "@/lib/format"
import type { Site } from "@/lib/data"

export function Stats({ site }: { site: Site }) {
  const f = site.facts
  const items = [
    { value: f.lrNewRecall, format: "pct" as const, label: "of 2026 scams caught by the case's baseline model" },
    { value: f.minLlmNewRecall, format: "pct" as const, label: "caught by the worst of our four Claude runs" },
    { value: f.rec.recall, format: "pct" as const, label: "caught by the recommended cascade" },
    { value: f.rec.bill, format: "inr" as const, label: "a month for 2 million SMS (short message service texts), against ₹92,000 for an LLM (large language model) on everything" },
  ]
  return (
    <section aria-label="Headline results" className="border-y bg-subtle">
      <div className="section grid grid-cols-2 lg:grid-cols-4">
        {items.map((it, k) => (
          <div key={k} className="grid content-start gap-2 border-border px-2 py-10 not-first:border-l max-lg:nth-3:border-l-0 max-lg:nth-[n+3]:border-t sm:px-6">
            <AnimatedNumber value={it.value} format={it.format} countUp className="text-4xl font-semibold tracking-[-0.04em] sm:text-5xl" />
            <p className="max-w-[16rem] text-sm leading-snug text-muted-foreground">{it.label}</p>
          </div>
        ))}
      </div>
      <div className="section flex flex-wrap items-center justify-center gap-x-8 gap-y-2 border-t py-5 text-[13px] text-muted-foreground">
        <span>TF-IDF (term frequency–inverse document frequency) + logistic regression</span>
        <span>Claude Haiku 5.5</span>
        <span>Claude Opus 5.5</span>
        <span>zero-shot and few-shot</span>
        <span>{int(f.calls)} recorded API (application programming interface) calls, {f.errors} failed</span>
        <span>{usd(f.spendUsd)} in total</span>
      </div>
    </section>
  )
}
