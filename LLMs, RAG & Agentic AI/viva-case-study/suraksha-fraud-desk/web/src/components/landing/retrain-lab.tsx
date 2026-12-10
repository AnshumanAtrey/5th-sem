"use client"

import { useMemo, useState } from "react"
import { Area, CartesianGrid, ComposedChart, Line, ReferenceDot, ReferenceLine, XAxis, YAxis } from "recharts"
import { ChartContainer, ChartTooltip, type ChartConfig } from "@/components/ui/chart"
import { Slider } from "@/components/ui/slider"
import { AnimatedNumber } from "@/components/site/animated-number"
import { f3, pct } from "@/lib/format"
import type { RetrainGrid } from "@/lib/data"

const RAMP = ["#a9cdf6", "#6aa9ef", "#257de0", "#1757ac", "#0e3d7e"] // ordinal blues, light to dark by weight

export function RetrainLab({ grid }: { grid: RetrainGrid }) {
  const [weight, setWeight] = useState(10)
  const [errIdx, setErrIdx] = useState(0)
  const rates = grid.error_rates
  const cell = (w: number, e: number) => grid.cells.find((c) => c.weight === w && Math.abs(c.error_rate - e) < 1e-9)!
  const e = rates[errIdx]
  const c = cell(weight, e)
  const colorOf = (w: number) => RAMP[grid.weights.indexOf(w)]

  const data = useMemo(() => rates.map((r) => ({
    e: r,
    ...Object.fromEntries(grid.weights.map((w) => [`w${w}`, cell(w, r).recall_mean])),
    band: [cell(weight, r).recall_mean - cell(weight, r).recall_std, cell(weight, r).recall_mean + cell(weight, r).recall_std],
    f1: cell(weight, r).f1_mean,
  })), [grid, weight]) // eslint-disable-line react-hooks/exhaustive-deps
  const config = Object.fromEntries([
    ...grid.weights.map((w) => [`w${w}`, { label: `New messages × ${w}`, color: colorOf(w) }]),
    ["f1", { label: "Old-SMS macro-F1", color: "#9aa1ad" }],
  ]) satisfies ChartConfig

  return (
    <div className="grid gap-4">
        <p className="text-sm text-muted-foreground">
          Week 1&apos;s 2026 messages get Claude&apos;s labels and join the training set; the retrained baseline is scored on week 2.
          Then a share of Claude&apos;s phishing labels is corrupted, to see what a bad teacher does.
        </p>
        <div className="frame grid gap-6 p-4 sm:p-6 lg:grid-cols-[300px_1fr]">
          <div className="grid content-start gap-6">
            <div className="grid gap-3">
              <div className="flex items-baseline justify-between text-sm">
                <label htmlFor="rt-error" className="text-muted-foreground">Claude&apos;s phishing labels that are wrong</label>
                <span className="font-semibold tabular">{pct(e)}</span>
              </div>
              <Slider id="rt-error" min={0} max={rates.length - 1} step={1} value={[errIdx]} onValueChange={([v]) => setErrIdx(v)} aria-label="Share of wrong labels" />
            </div>
            <div className="grid gap-2">
              <span className="text-sm text-muted-foreground">Weight on each new message</span>
              <div className="grid grid-cols-5 gap-1 rounded-lg bg-muted p-1" role="radiogroup" aria-label="Weight on new messages">
                {grid.weights.map((w) => (
                  <button key={w} type="button" role="radio" aria-checked={weight === w} onClick={() => setWeight(w)}
                    className="grid h-8 place-items-center rounded-md text-xs font-medium text-muted-foreground transition-all aria-checked:bg-background aria-checked:text-foreground aria-checked:shadow-sm">
                    {w}×
                  </button>
                ))}
              </div>
            </div>
            <div className="grid gap-3">
              <div className="grid gap-1 rounded-xl border bg-background p-4">
                <span className="text-xs text-muted-foreground">Week-2 scams caught</span>
                <AnimatedNumber value={c.recall_mean} format="pct" className="text-3xl font-semibold tracking-tight" />
                <span className="text-[11px] text-muted-foreground tabular">±{pct(c.recall_std, 1)} across {grid.seeds} random splits; {pct(grid.before.recall_mean)} before retraining</span>
              </div>
              <div className="grid gap-1 rounded-xl border bg-background p-4">
                <span className="text-xs text-muted-foreground">Old-SMS macro-F1</span>
                <AnimatedNumber value={c.f1_mean} format="f3" className="text-3xl font-semibold tracking-tight" />
                <span className="text-[11px] text-muted-foreground">{f3(grid.before.f1_mean)} before. It barely moves, so a dashboard on old data never sees the damage.</span>
              </div>
            </div>
          </div>

          <div className="grid content-start gap-3">
            <div className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-muted-foreground">
              {grid.weights.map((w) => (
                <button key={w} type="button" onClick={() => setWeight(w)} className="inline-flex items-center gap-1.5 hover:text-foreground">
                  <span className="h-0.5 w-4 rounded-full" style={{ background: colorOf(w), height: w === weight ? 3 : 2 }} />× {w}
                </button>
              ))}
              <span className="inline-flex items-center gap-1.5"><span className="w-4 border-t-2 border-dashed border-[#9aa1ad]" />old-SMS macro-F1</span>
            </div>
            <ChartContainer config={config} className="chart-quiet aspect-auto h-[380px] w-full">
              <ComposedChart data={data} margin={{ top: 16, right: 16, left: -4, bottom: 4 }}>
                <CartesianGrid vertical={false} />
                <XAxis type="number" dataKey="e" domain={[0, rates.at(-1)!]} ticks={rates.filter((_, k) => k % 2 === 0)} tickFormatter={(v) => pct(Number(v))}
                  tickLine={false} axisLine={false} tickMargin={8} />
                <YAxis domain={[0, 1]} ticks={[0, 0.25, 0.5, 0.75, 1]} tickFormatter={(v) => pct(Number(v))} tickLine={false} axisLine={false} width={46} />
                <ChartTooltip cursor={{ stroke: "var(--border)" }} content={({ active, payload, label }) => {
                  if (!active || !payload?.length) return null
                  const d = payload[0].payload as Record<string, number>
                  return (
                    <div className="grid gap-1 rounded-lg border bg-background px-3 py-2 text-xs shadow-lg">
                      <span className="font-medium">{pct(Number(label))} of labels wrong</span>
                      {grid.weights.map((w) => (
                        <span key={w} className="flex justify-between gap-6 tabular"><span className="inline-flex items-center gap-1.5"><span className="size-2 rounded-full" style={{ background: colorOf(w) }} />weight {w}×</span>{pct(d[`w${w}`], 1)}</span>
                      ))}
                      <span className="flex justify-between gap-6 text-muted-foreground tabular"><span>old macro-F1 ({weight}×)</span>{f3(d.f1)}</span>
                    </div>
                  )
                }} />
                <Area dataKey="band" stroke="none" fill={colorOf(weight)} fillOpacity={0.14} isAnimationActive={false} />
                <ReferenceLine y={grid.before.recall_mean} stroke="var(--foreground)" strokeOpacity={0.5} strokeDasharray="4 4"
                  label={{ value: `Before retraining, ${pct(grid.before.recall_mean)}`, position: "insideBottomLeft", fontSize: 11, fill: "var(--muted-foreground)" }} />
                <Line dataKey="f1" stroke="#9aa1ad" strokeWidth={2} strokeDasharray="5 4" dot={false} isAnimationActive={false} />
                {grid.weights.map((w) => (
                  <Line key={w} dataKey={`w${w}`} type="monotone" stroke={colorOf(w)} strokeWidth={w === weight ? 3 : 1.5} strokeOpacity={w === weight ? 1 : 0.55}
                    dot={false} activeDot={w === weight ? { r: 4 } : false} isAnimationActive={false} />
                ))}
                <ReferenceDot x={e} y={c.recall_mean} r={6} fill={colorOf(weight)} stroke="#fff" strokeWidth={2}
                  label={{ value: pct(c.recall_mean), position: "top", offset: 10, fontSize: 12, fontWeight: 600, fill: "var(--foreground)" }} />
              </ComposedChart>
            </ChartContainer>
            <p className="text-xs text-muted-foreground">
              Mean of {grid.seeds} random week splits; the shaded band is ±1 standard deviation for the selected weight. Teacher: Claude Haiku 5.5 few-shot.
            </p>
          </div>
        </div>
    </div>
  )
}
