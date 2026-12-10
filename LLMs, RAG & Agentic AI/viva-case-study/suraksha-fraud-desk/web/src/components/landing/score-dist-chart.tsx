"use client"

import { Bar, BarChart, CartesianGrid, ReferenceArea, XAxis, YAxis } from "recharts"
import { ChartContainer, ChartLegend, ChartLegendContent, ChartTooltip, ChartTooltipContent, type ChartConfig } from "@/components/ui/chart"
import { pct } from "@/lib/format"
import type { Band } from "@/lib/runs"

const config = {
  fresh: { label: "2026 scams", color: "var(--foreground)" },
  old: { label: "Old phishing SMS", color: "#c4c8d0" },
} satisfies ChartConfig

type Bin = { bin: string; x: number; fresh: number; old: number; freshN: number; oldN: number }

export function ScoreDistChart({ bins, caseBand }: { bins: Bin[]; caseBand: Band }) {
  const top = Math.ceil(Math.max(...bins.flatMap((b) => [b.fresh, b.old])) * 10 + 1) / 10
  const ticks = Array.from({ length: Math.round(top * 10) + 1 }, (_, k) => k / 10).filter((t, k, a) => a.length <= 6 || k % 2 === 0)
  return (
    <ChartContainer config={config} className="chart-quiet aspect-auto h-[300px] w-full">
      <BarChart data={bins} margin={{ top: 18, right: 4, left: 0, bottom: 0 }} barGap={2} barCategoryGap="22%">
        <CartesianGrid vertical={false} />
        <ReferenceArea x1={caseBand[0].toFixed(1)} x2={(caseBand[1] - 0.1).toFixed(1)} fill="var(--foreground)" fillOpacity={0.04}
          stroke="var(--foreground)" strokeOpacity={0.35} strokeDasharray="4 4"
          label={{ value: "Case's band, 0.2–0.8: sent to Claude", position: "insideTop", fontSize: 11, fill: "var(--muted-foreground)", offset: 8 }} />
        <XAxis dataKey="bin" tickLine={false} axisLine={false} tickMargin={8} tickFormatter={(v) => `${v}`} />
        <YAxis tickLine={false} axisLine={false} width={44} tickFormatter={(v) => pct(Number(v))} ticks={ticks} domain={[0, top]} />
        <ChartTooltip cursor={{ fill: "var(--muted)", opacity: 0.6 }}
          content={<ChartTooltipContent labelFormatter={(v) => `Score ${v}–${(Number(v) + 0.1).toFixed(1)}`}
            formatter={(value, name, item) => (
              <span className="flex w-full items-center justify-between gap-4">
                <span className="flex items-center gap-1.5"><span className="size-2 rounded-[2px]" style={{ background: item.color }} />{config[name as keyof typeof config].label}</span>
                <span className="font-mono tabular">{pct(Number(value))} ({name === "fresh" ? item.payload.freshN : item.payload.oldN})</span>
              </span>
            )} hideIndicator />} />
        <Bar dataKey="fresh" fill="var(--color-fresh)" radius={[4, 4, 0, 0]} maxBarSize={24} />
        <Bar dataKey="old" fill="var(--color-old)" radius={[4, 4, 0, 0]} maxBarSize={24} />
        <ChartLegend content={<ChartLegendContent />} />
      </BarChart>
    </ChartContainer>
  )
}
