"use client"

import { useMemo, useState } from "react"
import { CartesianGrid, LabelList, ReferenceArea, ReferenceLine, Scatter, ScatterChart, XAxis, YAxis, ZAxis } from "recharts"
import { ChartContainer, ChartTooltip, type ChartConfig } from "@/components/ui/chart"
import { Slider } from "@/components/ui/slider"
import { inr, inrShort, pct } from "@/lib/format"
import { COLOR } from "@/lib/runs"

type Point = { key: string; label: string; family: string; shape: string; bill: number; recall: number; highlight?: boolean }
const DOMAIN: [number, number] = [100, 300000]
const toBudget = (v: number) => DOMAIN[0] * Math.pow(DOMAIN[1] / DOMAIN[0], v / 1000)
const fromBudget = (b: number) => Math.round((1000 * Math.log(b / DOMAIN[0])) / Math.log(DOMAIN[1] / DOMAIN[0]))
const nice = (x: number) => (x < 1000 ? Math.round(x / 10) * 10 : x < 10000 ? Math.round(x / 100) * 100 : Math.round(x / 1000) * 1000)
const LABELLED = new Set(["lr", "c-case", "c-rec", "of", "hz"])

function Mark(props: { cx?: number; cy?: number; payload?: Point & { within: boolean } }) {
  const { cx = 0, cy = 0, payload } = props
  if (!payload) return null
  const color = COLOR[payload.family as keyof typeof COLOR]
  const op = payload.within ? 1 : 0.28
  if (payload.shape === "diamond") {
    const r = payload.highlight ? 9 : 7
    return (
      <g opacity={op}>
        {payload.highlight && <circle cx={cx} cy={cy} r={16} fill={color} opacity={0.15} />}
        <path d={`M${cx},${cy - r} L${cx + r},${cy} L${cx},${cy + r} L${cx - r},${cy} Z`} fill={color} stroke="#fff" strokeWidth={2} />
      </g>
    )
  }
  return <circle cx={cx} cy={cy} r={6} fill={color} stroke="#fff" strokeWidth={2} opacity={op} />
}

/** Every option on one plane, with a budget line: what is the most you can catch for this much a month? */
export function CostChart({ points }: { points: Point[] }) {
  const [v, setV] = useState(fromBudget(2000))
  const budget = nice(toBudget(v))
  const data = useMemo(() => points.map((p) => ({ ...p, within: p.bill <= budget })), [points, budget])
  const best = data.filter((p) => p.within).sort((a, b) => b.recall - a.recall || a.bill - b.bill)[0]
  const config = { bill: { label: "Monthly bill" } } satisfies ChartConfig

  return (
    <div className="grid gap-6">
      <div className="grid gap-6 lg:grid-cols-[1fr_1.2fr] lg:items-end">
        <div className="grid gap-1">
          <h3 className="text-lg font-semibold tracking-tight">Every option, bill against recall</h3>
          <p className="text-sm text-muted-foreground">Circles run one model on all traffic; diamonds are cascades. The bill axis is logarithmic.</p>
        </div>
        <div className="grid gap-3 rounded-xl border bg-subtle p-4">
          <div className="flex items-baseline justify-between gap-3 text-sm">
            <label htmlFor="budget" className="text-muted-foreground">Monthly budget</label>
            <span className="font-semibold tabular">{inr(budget)}</span>
          </div>
          <Slider id="budget" min={0} max={1000} step={1} value={[v]} onValueChange={([x]) => setV(x)} aria-label="Monthly budget" />
          <p className="text-sm leading-snug" aria-live="polite">
            {best ? <>The most it buys: <strong className="font-semibold">{pct(best.recall)}</strong> of 2026 scams, with <strong className="font-semibold">{best.label.charAt(0).toLowerCase() + best.label.slice(1)}</strong> ({inr(best.bill)}).</>
              : <>Nothing fits: even the baseline costs {inr(points[0].bill)}.</>}
          </p>
        </div>
      </div>
      <ChartContainer config={config} className="chart-quiet aspect-auto h-[380px] w-full">
        <ScatterChart margin={{ top: 24, right: 24, bottom: 8, left: -8 }}>
          <CartesianGrid />
          <ReferenceArea x1={budget} x2={DOMAIN[1]} fill="var(--foreground)" fillOpacity={0.035} />
          <ReferenceLine x={budget} stroke="var(--foreground)" strokeWidth={1.5} label={{ value: `Budget ${inr(budget)}`, position: "insideBottomRight", fontSize: 11, fill: "var(--foreground)", offset: 8 }} />
          <XAxis type="number" dataKey="bill" scale="log" domain={DOMAIN} ticks={[100, 300, 1000, 3000, 10000, 30000, 100000, 300000]}
            tickFormatter={(x) => inrShort(Number(x))} tickLine={false} axisLine={false} allowDataOverflow />
          <YAxis type="number" dataKey="recall" domain={[0, 1.05]} ticks={[0, 0.25, 0.5, 0.75, 1]} tickFormatter={(x) => pct(Number(x))} tickLine={false} axisLine={false} width={46} />
          <ZAxis range={[120, 120]} />
          <ChartTooltip cursor={false} content={({ active, payload }) => {
            const p = active && payload?.[0]?.payload as (Point | undefined)
            if (!p) return null
            return (
              <div className="grid gap-1 rounded-lg border bg-background px-3 py-2 text-xs shadow-lg">
                <span className="font-medium">{p.label}</span>
                <span className="text-muted-foreground tabular">{inr(p.bill)} a month, catches {pct(p.recall, 1)}</span>
              </div>
            )
          }} />
          <Scatter data={data} shape={<Mark />} isAnimationActive={false}>
            <LabelList dataKey="label" content={(props) => {
              const { x = 0, y = 0, value, index } = props as { x?: number; y?: number; value?: string; index?: number }
              const p = data[index ?? 0]
              if (!p || !LABELLED.has(p.key)) return null
              const right = p.bill < 20000 && p.key !== "c-rec" && p.key !== "c-case"
              return (
                <text x={Number(x) + (right ? 16 : -10)} y={Number(y) + (p.key === "hz" ? 18 : 4)} textAnchor={right ? "start" : "end"}
                  className={p.highlight ? "fill-foreground text-xs font-semibold" : "fill-muted-foreground text-[11px]"} opacity={p.within ? 1 : 0.5}>
                  {value}
                </text>
              )
            }} />
          </Scatter>
        </ScatterChart>
      </ChartContainer>
    </div>
  )
}
