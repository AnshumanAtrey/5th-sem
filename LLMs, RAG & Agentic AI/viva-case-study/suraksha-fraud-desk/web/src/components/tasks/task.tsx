import type { ReactNode } from "react"
import { cn } from "cn"

/** One task of the case paper: its number and title as the section heading. */
export function TaskSection({ id, num, title, intro, tint, children }: {
  id: string; num: string; title: string; intro?: ReactNode; tint?: boolean; children: ReactNode
}) {
  return (
    <section id={id} className={cn("scroll-mt-16", tint && "border-y bg-subtle")}>
      <div className="section grid gap-14 py-20 sm:py-28">
        <div className="grid max-w-3xl gap-4">
          <span className="eyebrow-pill w-fit"><span className="font-semibold text-foreground">Task {num}</span></span>
          <h2 className="heading-lg">{title}</h2>
          {intro && <p className="lede">{intro}</p>}
        </div>
        <div className="grid gap-16">{children}</div>
      </div>
    </section>
  )
}

/** One question from the case paper, word for word, with our answer and the evidence behind it. */
export function Question({ id, tag, question, answer, extra, children }: {
  id: string; tag: string; question: string; answer: ReactNode; extra?: ReactNode; children?: ReactNode
}) {
  return (
    <article id={id} className="grid scroll-mt-20 gap-6">
      <div className="grid gap-5 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.35fr)] lg:gap-12">
        <div className="grid content-start gap-3">
          <span className="w-fit rounded-md border bg-background px-2 py-0.5 font-mono text-xs text-muted-foreground">Question {tag}</span>
          <h3 className="text-xl leading-snug font-semibold tracking-tight text-balance sm:text-[22px]">{question}</h3>
        </div>
        <div className="answer grid content-start gap-3 text-[15px] leading-relaxed text-muted-foreground [&_strong]:font-medium [&_strong]:text-foreground">
          {answer}
        </div>
      </div>
      {extra}
      {children}
    </article>
  )
}
