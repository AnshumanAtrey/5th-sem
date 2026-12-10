// Small shared pieces: section headings, verdict and outcome chips, machine swatches.
import type { ReactNode } from "react"
import { CheckCircleIcon, MegaphoneIcon, SealCheckIcon, WarningOctagonIcon, XCircleIcon } from "@phosphor-icons/react/ssr"
import { cn } from "cn"
import { RUNS, runColor, type Label, type RunKey } from "@/lib/runs"

export function SectionHeading({ id, kicker, title, children, className, align = "left" }: {
  id?: string; kicker: ReactNode; title: ReactNode; children?: ReactNode; className?: string; align?: "left" | "center"
}) {
  return (
    <div id={id} className={cn("grid gap-4", align === "center" ? "mx-auto max-w-3xl justify-items-center text-center" : "max-w-3xl", className)}>
      <span className="eyebrow-pill w-fit">{kicker}</span>
      <h2 className="heading-lg">{title}</h2>
      {children && <p className="lede max-w-2xl">{children}</p>}
    </div>
  )
}

const VERDICT: Record<Label, { icon: typeof SealCheckIcon; cls: string }> = {
  phishing: { icon: WarningOctagonIcon, cls: "bg-bad/10 text-bad-ink ring-bad/20" },
  legitimate: { icon: SealCheckIcon, cls: "bg-muted text-foreground ring-border" },
  promotional: { icon: MegaphoneIcon, cls: "bg-muted text-foreground ring-border" },
}

export function Verdict({ label, className }: { label: Label | null | undefined; className?: string }) {
  if (!label) return <span className={cn("inline-flex h-6 items-center rounded-full px-2 text-xs text-muted-foreground ring-1 ring-border", className)}>no answer</span>
  const v = VERDICT[label]
  const Icon = v.icon
  return (
    <span className={cn("inline-flex h-6 items-center gap-1 rounded-full px-2 text-xs font-medium capitalize ring-1 ring-inset", v.cls, className)}>
      <Icon weight="fill" className="size-3.5" /> {label}
    </span>
  )
}

export function Outcome({ truth, answer }: { truth: Label; answer: Label | null | undefined }) {
  const ok = answer === truth
  const text = ok ? (truth === "phishing" ? "Scam caught" : "Right box") : truth === "phishing" ? "Scam missed" : answer === "phishing" ? "False alarm" : "Wrong box"
  const Icon = ok ? CheckCircleIcon : XCircleIcon
  return (
    <span className={cn("inline-flex items-center gap-1 text-xs font-medium", ok ? "text-good-ink" : "text-bad-ink")}>
      <Icon weight="fill" className="size-4" /> {text}
    </span>
  )
}

export function Swatch({ run, className }: { run: RunKey; className?: string }) {
  return <span aria-hidden className={cn("inline-block size-2.5 shrink-0 rounded-full", className)} style={{ background: runColor(run) }} />
}

export function RunName({ run }: { run: RunKey }) {
  return (
    <span className="inline-flex items-center gap-2">
      <Swatch run={run} /> {RUNS[run].label}
    </span>
  )
}
