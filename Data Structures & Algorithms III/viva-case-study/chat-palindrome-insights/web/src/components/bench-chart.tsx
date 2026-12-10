"use client"

import { useState } from "react"
import { CartesianGrid, Line, LineChart, ResponsiveContainer, XAxis, YAxis } from "recharts"
import { cn } from "cn"
import type { BenchRow } from "@/lib/data"

const SERIES = [
  { algorithm: "manacher", input: "worst", name: "Manacher · aaaa…", color: "var(--man)", dash: "" },
  { algorithm: "manacher", input: "laugh", name: "Manacher · hahaha…", color: "var(--man)", dash: "6 3" },
  { algorithm: "manacher", input: "random", name: "Manacher · random letters", color: "var(--man)", dash: "2 3" },
  { algorithm: "expand_around_centre", input: "worst", name: "Expand around centre · aaaa…", color: "var(--exp)", dash: "" },
  { algorithm: "expand_around_centre", input: "laugh", name: "Expand around centre · hahaha…", color: "var(--exp)", dash: "6 3" },
  { algorithm: "expand_around_centre", input: "random", name: "Expand around centre · random letters", color: "var(--exp)", dash: "2 3" },
] as const

const SUP = "⁰¹²³⁴⁵⁶⁷⁸⁹"
const pow = (x: number) => {  // ticks are powers of ten: 10², 10³, ...
  const e = Math.round(Math.log10(x))
  return e <= 1 ? String(10 ** e) : `10${SUP[e]}`
}
const secs = (x: number) => (x >= 1 ? `${x} s` : x >= 1e-3 ? `${+(x * 1e3).toFixed(3)} ms` : `${+(x * 1e6).toFixed(0)} µs`)

/** Log-log: time or comparisons against message length, for both algorithms on three kinds of input. */
export function BenchChart({ rows }: { rows: BenchRow[] }) {
  const [metric, setMetric] = useState<"seconds" | "comparisons">("comparisons")
  const yTicks = metric === "seconds" ? [1e-5, 1e-4, 1e-3, 1e-2, 1e-1, 1, 10] : [1e2, 1e3, 1e4, 1e5, 1e6, 1e7, 1e8]
  return (
    <div className="grid gap-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="inline-flex rounded-lg border bg-subtle p-0.5" role="tablist" aria-label="Measure">
          {(["comparisons", "seconds"] as const).map((m) => (
            <button key={m} type="button" role="tab" aria-selected={metric === m} onClick={() => setMetric(m)}
              className={cn("rounded-md px-3 py-1 text-sm", metric === m ? "bg-background font-medium shadow-sm" : "text-muted-foreground")}>
              {m === "comparisons" ? "Character comparisons (exact)" : "Time on this laptop"}
            </button>
          ))}
        </div>
        <span className="text-xs text-muted-foreground">both axes logarithmic: slope 1 = linear, slope 2 = quadratic</span>
      </div>
      <div className="chart-quiet h-[340px] w-full">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart margin={{ top: 8, right: 16, bottom: 8, left: 8 }}>
            <CartesianGrid />
            <XAxis type="number" dataKey="n" scale="log" domain={[100, 1_000_000]} ticks={[100, 1_000, 10_000, 100_000, 1_000_000]}
              tickFormatter={pow} allowDataOverflow label={{ value: "message length n", position: "insideBottom", offset: -4, fontSize: 11 }} />
            <YAxis type="number" scale="log" domain={[yTicks[0], yTicks[yTicks.length - 1]]} ticks={yTicks} allowDataOverflow
              tickFormatter={metric === "seconds" ? secs : pow} width={64} />
            {SERIES.map((s) => (
              <Line key={s.name} name={s.name} type="linear" dataKey="y" stroke={s.color} strokeWidth={2} strokeDasharray={s.dash}
                dot={{ r: 3, fill: s.color }} isAnimationActive={false}
                data={rows.filter((r) => r.algorithm === s.algorithm && r.input === s.input).map((r) => ({ n: r.n, y: r[metric] }))} />
            ))}
          </LineChart>
        </ResponsiveContainer>
      </div>
      <ul className="grid gap-x-6 gap-y-1.5 text-xs text-muted-foreground sm:grid-cols-2">
        {SERIES.map((s) => (
          <li key={s.name} className="flex items-center gap-2">
            <svg width="26" height="6" aria-hidden><line x1="0" y1="3" x2="26" y2="3" stroke={s.color} strokeWidth="2" strokeDasharray={s.dash} /></svg>
            {s.name}
          </li>
        ))}
      </ul>
    </div>
  )
}
