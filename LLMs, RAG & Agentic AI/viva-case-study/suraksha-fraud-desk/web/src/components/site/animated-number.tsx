"use client"

import { useEffect, useRef } from "react"
import { animate, useInView, useReducedMotion } from "motion/react"
import { cn } from "cn"
import { FORMATS, type FormatName } from "@/lib/format"

/** A number that rolls to its new value; with countUp it rolls up from zero the first time it scrolls into view. */
export function AnimatedNumber({ value, format = "int", countUp = false, className }: {
  value: number; format?: FormatName; countUp?: boolean; className?: string
}) {
  const ref = useRef<HTMLSpanElement>(null)
  const inView = useInView(ref, { once: true, amount: 0.5 })
  const reduce = useReducedMotion()
  const shown = useRef<number | null>(null)
  const f = FORMATS[format]

  useEffect(() => {
    const el = ref.current
    if (!el) return
    if (shown.current === null) {
      // first run: below the fold, park at zero and wait to be seen; otherwise the server's text is already right
      if (countUp && !inView && !reduce) { el.textContent = f(0); shown.current = 0; return }
      if (!countUp) { shown.current = value; return }
    }
    if (countUp && !inView) return
    const from = shown.current ?? 0
    shown.current = value
    if (reduce || from === value) { el.textContent = f(value); return }
    const c = animate(from, value, { duration: countUp && from === 0 ? 1.1 : 0.55, ease: [0.22, 1, 0.36, 1], onUpdate: (v) => { el.textContent = f(v) } })
    return () => c.stop()
  }, [value, inView, countUp, reduce, f])

  return <span ref={ref} className={cn("tabular", className)}>{f(value)}</span>
}
