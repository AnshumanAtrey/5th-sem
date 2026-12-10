import { ArrowsSplitIcon, CheckCircleIcon } from "@phosphor-icons/react/ssr"
import { f3, inr, pct } from "@/lib/format"
import type { Site } from "@/lib/data"

export function Recommendation({ site }: { site: Site }) {
  const { facts: f } = site
  const conditions = [
    ["Audit the teacher.", "A person checks a sample of each week's Claude labels before they reach the retrain."],
    ["Watch the routed share.", "During a new campaign most of its messages get routed and the bill rises. A rising share is itself the alarm."],
    ["Treat SMS (short message service) text as data.", "The prompt fences each message in <sms> tags and never follows instructions inside it."],
    ["Re-test on Suraksha's own traffic.", "Our data is a public proxy. Validate the band on labelled production SMS before go-live."],
  ]
  const changes = [
    "Volume grows 50×, or the routed share stays high for weeks: fine-tune a small open model in-house.",
    "Regulators want word-by-word reasons: keep the baseline as the decision of record, show Claude's reason to analysts.",
    `Opus only where it pays: in the band it catches the same ${pct(f.rec.recall)} for about 25× the bill.`,
  ]
  return (
    <section id="recommendation" className="section py-24 sm:py-32">
      <div className="relative overflow-hidden rounded-3xl bg-foreground p-8 text-background sm:p-12">
        <div aria-hidden className="pointer-events-none absolute -top-40 -right-40 size-[520px] rounded-full opacity-40 blur-3xl"
          style={{ background: "radial-gradient(closest-side, #f4723066, transparent)" }} />
        <div className="relative grid gap-12 lg:grid-cols-[1.1fr_1fr]">
          <div className="grid content-start gap-6">
            <span className="inline-flex w-fit items-center gap-2 rounded-full border border-background/20 px-3 py-1 text-xs text-background/70">
              <ArrowsSplitIcon className="size-3.5" /> Recommendation
            </span>
            <h2 className="text-3xl leading-[1.08] font-semibold tracking-[-0.035em] text-balance sm:text-[2.6rem]">
              Ship a wider cascade with the small model.
            </h2>
            <p className="max-w-xl text-base leading-relaxed text-background/70">
              The baseline scores every message. Every score between 0.05 and 0.80 goes to Claude Haiku 5.5, few-shot. Claude&apos;s labels
              are sampled by a person each week and fed back into a weekly retrain of the baseline.
            </p>
            <dl className="grid grid-cols-3 gap-4 border-t border-background/15 pt-6">
              {[[inr(f.rec.bill), `a month, against ${inr(f.caseLlmMonthly)} for an LLM (large language model) on everything`], [pct(f.rec.recall), `of 2026 scams caught, against ${pct(f.lrNewRecall)} alone`], [f3(f.rec.f1), "macro-F1 (average F1 score of the three boxes) on old SMS"]].map(([v, l]) => (
                <div key={l} className="grid content-start gap-1">
                  <dd className="text-2xl font-semibold tracking-tight tabular sm:text-3xl">{v}</dd>
                  <dt className="order-last text-xs leading-snug text-background/60">{l}</dt>
                </div>
              ))}
            </dl>
          </div>
          <div className="grid content-start gap-8">
            <div className="grid gap-4">
              <h3 className="text-sm font-medium text-background/60">Conditions that come with it</h3>
              <ul className="grid gap-4">
                {conditions.map(([t, d]) => (
                  <li key={t} className="flex gap-3 text-sm leading-relaxed">
                    <CheckCircleIcon weight="fill" className="mt-0.5 size-4 shrink-0 text-haiku" />
                    <span><strong className="font-medium">{t}</strong> <span className="text-background/65">{d}</span></span>
                  </li>
                ))}
              </ul>
            </div>
            <div className="grid gap-3 rounded-2xl border border-background/15 p-5">
              <h3 className="text-sm font-medium text-background/60">What would change it</h3>
              <ul className="grid gap-2.5 text-sm leading-relaxed text-background/75">
                {changes.map((c) => <li key={c}>{c}</li>)}
              </ul>
            </div>
          </div>
        </div>
      </div>
    </section>
  )
}
