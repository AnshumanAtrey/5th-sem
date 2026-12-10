"use client"

import { useState } from "react"
import Link from "next/link"
import { Bar, BarChart, CartesianGrid, Cell, LabelList, XAxis, YAxis } from "recharts"
import { ArrowUpRightIcon } from "@phosphor-icons/react/ssr"
import { cn } from "cn"
import { ChartContainer, ChartTooltip, ChartTooltipContent, type ChartConfig } from "@/components/ui/chart"
import { ToggleGroup, ToggleGroupItem } from "@/components/ui/toggle-group"
import { Swatch } from "@/components/site/bits"
import { f3, int, pct } from "@/lib/format"
import { COLOR, LABELS, RUNS, runColor, type RunKey } from "@/lib/runs"
import type { RunResult } from "@/lib/data"

type SetKey = "test" | "new_scam"
type Results = Record<SetKey, Record<RunKey, RunResult>>
type Measure = "f1" | "precision" | "recall"
const BOX: Record<string, string> = { phishing: "Phishing", legitimate: "Legitimate", promotional: "Promotional", macro: "Macro-F1" }

function Seg<T extends string>({ value, onChange, items, label }: { value: T; onChange: (v: T) => void; items: [T, React.ReactNode][]; label: string }) {
  return (
    <ToggleGroup type="single" variant="outline" size="sm" value={value} onValueChange={(v) => v && onChange(v as T)} aria-label={label}
      className="rounded-lg bg-background">
      {items.map(([v, l]) => (
        <ToggleGroupItem key={v} value={v} className="px-3 text-xs data-[state=on]:bg-foreground data-[state=on]:text-background">{l}</ToggleGroupItem>
      ))}
    </ToggleGroup>
  )
}

/** Precision, recall or F1 per box on the old test set, baseline against both Claude models. */
export function OldScores({ results, testCount }: { results: Results; testCount: number }) {
  const [mode, setMode] = useState<"zero" | "few">("zero")
  const [measure, setMeasure] = useState<Measure>("f1")
  const h = mode === "zero" ? "hz" : "hf"
  const o = mode === "zero" ? "oz" : "of"
  const trio: [RunKey, string][] = [["lr", "lr"], [h, "haiku"], [o, "opus"]]
  const old = results.test
  const boxes = measure === "f1" ? [...LABELS, "macro"] : LABELS
  const data = boxes.map((b) => ({
    box: BOX[b],
    ...Object.fromEntries(trio.map(([k, fam]) => [fam, b === "macro" ? old[k].macro : old[k].perClass.find((c) => c.label === b)![measure]])),
  }))
  const config = {
    lr: { label: RUNS.lr.label, color: COLOR.lr },
    haiku: { label: RUNS[h].label, color: COLOR.haiku },
    opus: { label: RUNS[o].label, color: COLOR.opus },
  } satisfies ChartConfig
  return (
    <div className="grid gap-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <p className="text-sm text-muted-foreground">{int(testCount)} older SMS, the kind of test set the case describes</p>
        <div className="flex flex-wrap gap-2">
          <Seg label="Claude prompt" value={mode} onChange={setMode} items={[["zero", "Zero-shot"], ["few", "Few-shot"]]} />
          <Seg label="Measure" value={measure} onChange={setMeasure} items={[["f1", "F1"], ["precision", "Precision"], ["recall", "Recall"]]} />
        </div>
      </div>
      <ChartContainer config={config} className="chart-quiet aspect-auto h-[300px] w-full">
        <BarChart data={data} margin={{ top: 22, right: 0, left: 0, bottom: 0 }} barGap={2} barCategoryGap="24%">
          <CartesianGrid vertical={false} />
          <XAxis dataKey="box" tickLine={false} axisLine={false} tickMargin={10} />
          <YAxis tickLine={false} axisLine={false} width={48} domain={[0, 1]} ticks={[0, 0.25, 0.5, 0.75, 1]} tickFormatter={(v) => pct(Number(v))} />
          <ChartTooltip cursor={{ fill: "var(--muted)", opacity: 0.6 }} content={<ChartTooltipContent formatter={(v, name) => (
            <span className="flex w-full items-center justify-between gap-4"><span className="flex items-center gap-1.5"><span className="size-2 rounded-[2px]" style={{ background: config[name as keyof typeof config].color }} />{config[name as keyof typeof config].label}</span><span className="font-mono tabular">{f3(Number(v))}</span></span>
          )} hideIndicator />} />
          {(["lr", "haiku", "opus"] as const).map((fam) => (
            <Bar key={fam} dataKey={fam} fill={`var(--color-${fam})`} radius={[4, 4, 0, 0]} maxBarSize={24} animationDuration={500}>
              {fam === "opus" && measure === "f1" && <LabelList dataKey={fam} position="top" offset={6} className="fill-foreground text-[11px] font-medium" formatter={(v: unknown) => f3(Number(v))} />}
            </Bar>
          ))}
        </BarChart>
      </ChartContainer>
      <div className="flex flex-wrap gap-x-5 gap-y-1 text-xs text-muted-foreground">
        {trio.map(([k]) => <span key={k} className="inline-flex items-center gap-1.5"><Swatch run={k} />{RUNS[k].label}</span>)}
      </div>
    </div>
  )
}

/** Share of the 2026 scams each model catches, with its false alarms on normal 2026 messages. */
export function NewRecall({ results, normalCount }: { results: Results; normalCount: number }) {
  const fresh = results.new_scam
  const data = (["lr", "hz", "hf", "oz", "of"] as RunKey[]).map((k) => {
    const pc = fresh[k].perClass.find((c) => c.label === "phishing")!
    const cm = fresh[k].confusion
    return { key: k, name: RUNS[k].label, recall: pc.recall, caught: Math.round(pc.recall * pc.support), support: pc.support, alarms: cm[1][0] + cm[2][0] }
  })
  return (
    <div className="grid gap-4">
      <p className="text-sm text-muted-foreground">{data[0].support} India-specific and Hinglish scams no model trained on, plus {normalCount} normal messages</p>
      <ChartContainer config={{ recall: { label: "Recall", color: "var(--foreground)" } }} className="chart-quiet aspect-auto h-[260px] w-full">
        <BarChart data={data} layout="vertical" margin={{ top: 0, right: 64, left: 0, bottom: 0 }} barCategoryGap="28%">
          <CartesianGrid horizontal={false} />
          <XAxis type="number" domain={[0, 1]} ticks={[0, 0.25, 0.5, 0.75, 1]} tickFormatter={(v) => pct(Number(v))} tickLine={false} axisLine={false} />
          <YAxis type="category" dataKey="name" width={136} tickLine={false} axisLine={false} />
          <ChartTooltip cursor={{ fill: "var(--muted)", opacity: 0.6 }} content={<ChartTooltipContent hideIndicator formatter={(_, __, item) => (
            <span className="font-mono tabular">{item.payload.caught} of {item.payload.support} caught, {item.payload.alarms} false alarms</span>
          )} />} />
          <Bar dataKey="recall" radius={[0, 4, 4, 0]} maxBarSize={24} animationDuration={500}>
            {data.map((d) => <Cell key={d.key} fill={runColor(d.key)} />)}
            <LabelList dataKey="recall" position="right" offset={8} className="fill-foreground text-xs font-medium" formatter={(v: unknown) => pct(Number(v))} />
          </Bar>
        </BarChart>
      </ChartContainer>
      <p className="text-sm text-muted-foreground">False alarms on the {normalCount} normal 2026 messages: {data.map((d) => `${RUNS[d.key].short} ${d.alarms}`).join(", ")}.</p>
    </div>
  )
}

/** Confusion matrix per model and set; each cell opens those messages in the explorer. */
export function Confusion({ results, counts }: { results: Results; counts: Record<SetKey, number> }) {
  const [set, setSet] = useState<SetKey>("test")
  const [run, setRun] = useState<RunKey>("lr")
  const cm = results[set][run].confusion
  const rowTotals = cm.map((r) => r.reduce((a, b) => a + b, 0))
  return (
    <div className="grid gap-5 md:grid-cols-[minmax(0,1fr)_minmax(0,1.3fr)] md:gap-8">
      <div className="grid content-start gap-4">
        <p className="text-sm text-muted-foreground">Rows are the true box, columns the answer. Select a cell to read those messages and every model&apos;s reason.</p>
        <Seg label="Message set" value={set} onChange={setSet} items={[["test", `Old SMS ${int(counts.test)}`], ["new_scam", `2026 ${counts.new_scam}`]]} />
        <div className="flex flex-wrap gap-1.5" role="group" aria-label="Model">
          {(["lr", "hz", "hf", "oz", "of"] as RunKey[]).map((k) => (
            <button key={k} type="button" aria-pressed={run === k} onClick={() => setRun(k)}
              className="inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-xs text-muted-foreground transition-colors hover:text-foreground aria-pressed:border-foreground aria-pressed:text-foreground">
              <Swatch run={k} className="size-2" />{RUNS[k].short}
            </button>
          ))}
        </div>
        <Link href="/explorer/" className="group inline-flex w-fit items-center gap-1.5 text-sm font-medium">
          Browse all {int(counts.test + counts.new_scam)} messages <ArrowUpRightIcon className="size-3.5 transition-transform group-hover:translate-x-0.5 group-hover:-translate-y-0.5" />
        </Link>
      </div>
      <div className="grid grid-cols-[84px_repeat(3,1fr)] gap-1 text-xs">
        <span />
        {LABELS.map((l) => <span key={l} className="pb-1 text-center text-muted-foreground capitalize">{l}</span>)}
        {LABELS.map((t, r) => (
          <div key={t} className="contents">
            <span className="self-center pr-2 text-muted-foreground capitalize">{t}</span>
            {LABELS.map((pLabel, c) => {
              const n = cm[r][c]
              const share = rowTotals[r] ? n / rowTotals[r] : 0
              return n === 0 && rowTotals[r] === 0 ? (
                <span key={pLabel} className="grid h-14 place-items-center rounded-lg border border-dashed text-muted-foreground/50">–</span>
              ) : (
                <Link key={pLabel} href={`/explorer/?set=${set}&run=${run}&truth=${t}&answer=${pLabel}`}
                  aria-label={`${n} true ${t} answered ${pLabel}. Open them in the explorer.`}
                  className={cn("grid h-14 place-items-center rounded-lg text-sm font-semibold tabular transition-transform hover:scale-[1.04] hover:ring-2 hover:ring-foreground/20",
                    share > 0.5 ? "text-white" : "text-foreground")}
                  style={{ background: r === c ? `rgb(11 13 18 / ${0.06 + share * 0.86})` : n ? `rgb(220 60 61 / ${0.1 + share * 0.9})` : "var(--subtle)" }}>
                  {n}
                </Link>
              )
            })}
          </div>
        ))}
      </div>
    </div>
  )
}
