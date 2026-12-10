import type { Metadata } from "next"
import { Suspense } from "react"
import { Explorer } from "@/components/explorer/explorer"

export const metadata: Metadata = { title: "Message explorer" }

export default function ExplorerPage() {
  return (
    <div className="section py-12 sm:py-16">
      <div className="grid max-w-3xl gap-3">
        <span className="eyebrow-pill w-fit">Explorer</span>
        <h1 className="heading-lg">Every message, every answer</h1>
        <p className="lede">
          All test and 2026 messages with the true box, the score of the TF-IDF (term frequency–inverse document frequency) + logistic regression baseline and what each Claude run answered. Select a row for
          Claude&apos;s one-line reasons.
        </p>
      </div>
      <Suspense fallback={<div className="mt-10 h-96 animate-pulse rounded-2xl bg-muted" />}>
        <Explorer />
      </Suspense>
    </div>
  )
}
