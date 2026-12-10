import { ArrowRightIcon, ArrowUpRightIcon } from "@phosphor-icons/react/ssr"
import { Button } from "@/components/ui/button"
import { HeroDemo } from "./hero-demo"
import { inr, int, pct } from "@/lib/format"
import { RECOMMENDED } from "@/lib/runs"
import type { Site } from "@/lib/data"

export function Hero({ site }: { site: Site }) {
  const { facts, heroMessages, settings } = site
  return (
    <section className="relative isolate overflow-hidden">
      <div aria-hidden className="bg-grid absolute inset-0 -z-10" />
      <div aria-hidden className="absolute inset-x-0 -top-40 -z-10 mx-auto h-[520px] max-w-4xl rounded-full opacity-60 blur-3xl"
        style={{ background: "radial-gradient(closest-side, #257de01f, transparent), radial-gradient(closest-side at 70% 60%, #f472301a, transparent)" }} />
      <div className="section grid justify-items-center pt-16 pb-10 text-center sm:pt-24">
        <a href="#task-91-4" className="eyebrow-pill group transition-colors hover:border-foreground/20 hover:text-foreground">
          <span className="rounded-full bg-foreground px-1.5 py-px text-[10px] font-semibold text-background">Case 71</span>
          <span>Tested on {int(facts.messages)} SMS<span className="hidden sm:inline">, {facts.freshCount} of them from 2026</span></span>
          <ArrowRightIcon weight="bold" className="size-3 transition-transform group-hover:translate-x-0.5" />
        </a>
        <h1 className="heading-xl mt-7 max-w-4xl">
          Catch this year&apos;s SMS scams for {inr(facts.rec.bill)} a month.
        </h1>
        <p className="lede mt-6 max-w-2xl">
          The case&apos;s {inr(facts.lrMonthly)}-a-month TF-IDF (term frequency–inverse document frequency) model catches only {pct(facts.lrNewRecall)} of the Indian SMS (short message service) scams of 2026.
          We ran it against Claude Haiku 5.5 and Opus 5.5 on every message, then built the cascade that catches {pct(facts.rec.recall)}.
        </p>
        <div className="mt-8 flex flex-wrap justify-center gap-3">
          <Button asChild size="lg" className="h-11 rounded-full px-5 text-[15px]">
            <a href="#lab">Open the cascade lab <ArrowRightIcon weight="bold" data-icon="inline-end" /></a>
          </Button>
          <Button asChild variant="outline" size="lg" className="h-11 rounded-full px-5 text-[15px]">
            <a href="#recommendation">Read the recommendation <ArrowUpRightIcon data-icon="inline-end" /></a>
          </Button>
        </div>
      </div>
      <div className="section pb-20 sm:pb-28">
        <HeroDemo messages={heroMessages} caseBand={settings.case_band} ourBand={RECOMMENDED.band} />
      </div>
    </section>
  )
}
