"use client"

import { motion } from "motion/react"
import { cn } from "cn"
import type { Band } from "@/lib/runs"

const TICKS = [0, 0.05, 0.2, 0.5, 0.8, 1]
const pos = (p: number) => Math.sqrt(Math.max(0, Math.min(1, p))) * 100 // square-root scale: room for the low end

/** Where a phishing score falls against the case's band (outline) and ours (filled). */
export function ScoreRuler({ p, caseBand, ourBand, className }: { p: number | null; caseBand: Band; ourBand: Band; className?: string }) {
  return (
    <div className={cn("grid gap-2", className)}>
      <div className="relative h-8">
        <div className="absolute inset-x-0 top-1/2 h-1.5 -translate-y-1/2 rounded-full bg-muted" />
        <div className="absolute top-1/2 h-1.5 -translate-y-1/2 rounded-full bg-foreground/15"
          style={{ left: `${pos(ourBand[0])}%`, width: `${pos(ourBand[1]) - pos(ourBand[0])}%` }} />
        <div className="absolute top-1/2 h-4 -translate-y-1/2 rounded-md border border-dashed border-foreground/50"
          style={{ left: `${pos(caseBand[0])}%`, width: `${pos(caseBand[1]) - pos(caseBand[0])}%` }} />
        {p !== null && (
          <motion.div className="absolute top-0 bottom-0 w-0" initial={false} animate={{ left: `${pos(p)}%` }}
            transition={{ type: "spring", stiffness: 140, damping: 20 }}>
            <span className="absolute top-1/2 left-0 size-3.5 -translate-x-1/2 -translate-y-1/2 rounded-full border-2 border-background bg-foreground shadow" />
          </motion.div>
        )}
      </div>
      <div className="relative h-4 text-[10px] text-muted-foreground">
        {TICKS.map((t) => (
          <span key={t} className="absolute -translate-x-1/2 tabular" style={{ left: `${pos(t)}%` }}>{t}</span>
        ))}
      </div>
      <div className="flex flex-wrap gap-x-4 gap-y-1 text-[11px] text-muted-foreground">
        <span className="inline-flex items-center gap-1.5"><span className="h-2.5 w-4 rounded-sm border border-dashed border-foreground/50" />Case&apos;s band {caseBand[0].toFixed(2)}–{caseBand[1].toFixed(2)}</span>
        <span className="inline-flex items-center gap-1.5"><span className="h-2.5 w-4 rounded-sm bg-foreground/15" />Our band {ourBand[0].toFixed(2)}–{ourBand[1].toFixed(2)}</span>
      </div>
    </div>
  )
}
