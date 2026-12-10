"use client"

import { useDeferredValue, useEffect, useMemo, useState } from "react"
import { CartesianGrid, Line, LineChart, ReferenceDot, ReferenceLine, XAxis, YAxis } from "recharts"
import { Slider as SliderPrimitive } from "radix-ui"
import { cn } from "cn"
import { ChartContainer, ChartTooltip, type ChartConfig } from "@/components/ui/chart"
import { AnimatedNumber } from "@/components/site/animated-number"
import { Swatch } from "@/components/site/bits"
import { Swarm, SWARM_MARGIN, useWidth } from "./swarm"
import { PRESET_EVENT, takePendingPreset, type PresetEvent } from "./simulate-button"
import { inBand, runCascade } from "@/lib/cascade"
import { band as fmtBand, f3, inr, inrShort, pct } from "@/lib/format"
import { LLM_KEYS, NEVER, RECOMMENDED, RUNS, answer, runColor, type Band, type CascadeCosts, type LabRow, type LlmKey } from "@/lib/runs"

const PRESETS: { label: string; band: Band }[] = [
  { label: "Case, 0.20–0.80", band: [0.2, 0.8] },
  { label: "Ours, 0.05–0.80", band: [0.05, 0.8] },
  { label: "0.10–0.80", band: [0.1, 0.8] },
  { label: "Everything to Claude", band: [0, 1] },
]
// slider positions live on the square-root scale of the chart, so a thumb sits exactly over its score
const toPos = (s: number) => Math.round(Math.sqrt(Math.min(1, s)) * 1000)
const toScore = (v: number) => {
  const s = (v / 1000) ** 2
  return Number((s < 0.1 ? Math.round(s / 0.005) * 0.005 : Math.round(s / 0.01) * 0.01).toFixed(3))
}

function Kpi({ label, children, sub }: { label: string; children: React.ReactNode; sub: string }) {
  return (
    <div className="grid content-start gap-1 rounded-xl border bg-background p-4">
      <span className="text-xs text-muted-foreground">{label}</span>
      <span className="text-2xl font-semibold tracking-tight">{children}</span>
      <span className="text-[11px] leading-snug text-muted-foreground">{sub}</span>
    </div>
  )
}

export function CascadeLab({ rows, costs, caseBand }: { rows: LabRow[]; costs: CascadeCosts; caseBand: Band }) {
  const [run, setRun] = useState<LlmKey>(RECOMMENDED.run)
  const [band, setBandState] = useState<Band>(RECOMMENDED.band)
  // thumb positions are kept raw, so a key press is never rounded back to where it was
  const [pos, setPos] = useState<[number, number]>([toPos(RECOMMENDED.band[0]), toPos(RECOMMENDED.band[1])])
  const setBand = (b: Band) => { setBandState(b); setPos([toPos(b[0]), toPos(b[1])]) }
  const [ref, width] = useWidth<HTMLDivElement>()

  useEffect(() => {
    const apply = (d: { band: Band; run: LlmKey }) => { setRun(d.run); setBand(d.band) }
    const first = takePendingPreset()
    if (first) apply(first)
    const on = (e: Event) => { takePendingPreset(); apply((e as PresetEvent).detail) }
    window.addEventListener(PRESET_EVENT, on)
    return () => window.removeEventListener(PRESET_EVENT, on)
  }, []) // eslint-disable-line react-hooks/exhaustive-deps

  const sets = useMemo(() => {
    const test = rows.filter((r) => r.set === "test")
    const fresh = rows.filter((r) => r.set === "new_scam")
    return {
      test, fresh,
      scams: fresh.filter((r) => r.y === "phishing"),
      normal: fresh.filter((r) => r.y !== "phishing"),
      oldPhish: test.filter((r) => r.y === "phishing"),
      oldOther: test.filter((r) => r.y !== "phishing"),
    }
  }, [rows])

  const finalOf = (r: LabRow) => (inBand(r.p[0], band) ? answer(r, run) : r.lr)
  const old = runCascade(sets.test, run, band, costs)
  const fresh = runCascade(sets.fresh, run, band, costs)
  const base = useMemo(() => ({ old: runCascade(sets.test, run, NEVER, costs), fresh: runCascade(sets.fresh, run, NEVER, costs) }), [sets, run, costs])
  const alarms = sets.normal.filter((r) => finalOf(r) === "phishing").length
  const baseAlarms = sets.normal.filter((r) => r.lr === "phishing").length
  const color = runColor(run)

  // the small multiples: recall and bill as the lower edge moves, with the upper edge and the run held
  const off = band[0] > 1 // the baseline-alone plan: no score reaches the band
  const hiDeferred = Math.min(1, useDeferredValue(band[1]))
  const curve = useMemo(() => {
    const grid: number[] = []
    for (let lo = 0; lo < 0.1 - 1e-9; lo += 0.005) grid.push(Number(lo.toFixed(3)))
    for (let lo = 0.1; lo <= hiDeferred + 1e-9; lo += 0.01) grid.push(Number(lo.toFixed(3)))
    return grid.filter((lo) => lo <= hiDeferred).map((lo) => ({
      lo,
      recall: runCascade(sets.fresh, run, [lo, hiDeferred], costs).recall,
      bill: runCascade(sets.test, run, [lo, hiDeferred], costs).perMonth,
    }))
  }, [sets, run, hiDeferred, costs])

  const isPreset = (b: Band) => b[0] === band[0] && b[1] === band[1]
  const decidedBy = (r: LabRow) => (inBand(r.p[0], band) ? `Claude ${RUNS[run].label}` : "the baseline")

  return (
    <div className="grid gap-4">
      <p className="text-sm text-muted-foreground">
        The baseline scores every message. Scores inside the band go to Claude; the rest keep the baseline&apos;s answer.
        Every number below is recomputed in your browser from the recorded answers.
      </p>
      <div className="frame grid gap-6 p-4 sm:p-6">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div className="grid gap-2">
            <span className="text-xs font-medium text-muted-foreground">Claude run for the routed slice</span>
            <div className="flex flex-wrap gap-1.5" role="radiogroup" aria-label="Claude run">
              {LLM_KEYS.map((k) => (
                <button key={k} type="button" role="radio" aria-checked={run === k} onClick={() => setRun(k)}
                  className="inline-flex h-8 items-center gap-2 rounded-full border px-3 text-xs text-muted-foreground transition-colors hover:text-foreground aria-checked:border-foreground aria-checked:bg-foreground aria-checked:text-background">
                  <Swatch run={k} className="size-2" />{RUNS[k].label}
                </button>
              ))}
            </div>
          </div>
          <div className="grid gap-2">
            <span className="text-xs font-medium text-muted-foreground">Band presets</span>
            <div className="flex flex-wrap gap-1.5">
              {PRESETS.map((p) => (
                <button key={p.label} type="button" aria-pressed={isPreset(p.band)} onClick={() => setBand(p.band)}
                  className="h-8 rounded-full border px-3 text-xs text-muted-foreground transition-colors hover:text-foreground aria-pressed:border-foreground aria-pressed:text-foreground aria-pressed:shadow-[inset_0_0_0_1px_var(--foreground)]">
                  {p.label}
                </button>
              ))}
            </div>
          </div>
        </div>

        <div className="grid grid-cols-2 gap-3 md:grid-cols-5">
          <Kpi label="2026 scams caught" sub={`${pct(fresh.recall)}; baseline alone ${base.fresh.caught}`}>
            <AnimatedNumber value={fresh.caught} /> <span className="text-base font-normal text-muted-foreground">of {fresh.phishing}</span>
          </Kpi>
          <Kpi label="False alarms" sub={`of ${sets.normal.length} normal 2026 SMS; baseline ${baseAlarms}`}><AnimatedNumber value={alarms} /></Kpi>
          <Kpi label="Old-SMS macro-F1" sub={`baseline alone ${f3(base.old.macroF1)}`}><AnimatedNumber value={old.macroF1} format="f3" /></Kpi>
          <Kpi label="Traffic to Claude" sub={`${pct(fresh.share)} of 2026 messages`}><AnimatedNumber value={old.share} format="pct1" /></Kpi>
          <Kpi label="Monthly bill" sub={`2M SMS; baseline alone ${inr(base.old.perMonth)}`}><AnimatedNumber value={old.perMonth} format="inr" /></Kpi>
        </div>

        <div ref={ref} className="grid gap-1">
          {/* the band's two edges, on the same square-root scale as the dots */}
          <SliderPrimitive.Root className="relative flex h-12 w-full touch-none items-center select-none" min={0} max={1000} step={4} minStepsBetweenThumbs={1}
            value={pos} onValueChange={([a, b]) => { setPos([a, b]); setBandState([toScore(a), toScore(b)]) }}
            style={{ paddingLeft: SWARM_MARGIN.l, paddingRight: SWARM_MARGIN.r }} aria-label="Band sent to Claude">
            <SliderPrimitive.Track className="relative h-1.5 grow rounded-full bg-muted">
              <SliderPrimitive.Range className="absolute h-full rounded-full bg-foreground" />
            </SliderPrimitive.Track>
            {band.map((v, k) => (
              <SliderPrimitive.Thumb key={k} aria-label={k === 0 ? "Lower edge of the band" : "Upper edge of the band"} aria-valuetext={off ? "no band" : v.toFixed(3)}
                className="group relative block h-7 w-4 cursor-grab rounded-md border border-foreground bg-background shadow-md outline-none transition-[box-shadow,transform] hover:scale-105 focus-visible:ring-4 focus-visible:ring-foreground/15 active:cursor-grabbing">
                <span className="pointer-events-none absolute -top-7 left-1/2 -translate-x-1/2 rounded-md bg-foreground px-1.5 py-0.5 font-mono text-[11px] font-medium text-background tabular">{off ? "off" : v.toFixed(2)}</span>
                <span aria-hidden className="absolute inset-y-1.5 left-1/2 w-px -translate-x-1/2 bg-foreground/40" />
              </SliderPrimitive.Thumb>
            ))}
          </SliderPrimitive.Root>
          <Swarm width={width} band={band} caseBand={caseBand} finalOf={finalOf} decidedBy={decidedBy}
            rows={[
              { key: "scams", label: "2026 scams", sub: `${sets.scams.length} messages`, items: sets.scams },
              { key: "normal", label: "Normal 2026 messages", sub: `${sets.normal.length} from the Hinglish set`, items: sets.normal },
              { key: "oldph", label: "Old phishing SMS", sub: `${sets.oldPhish.length} messages`, items: sets.oldPhish },
            ]}
            hist={{ key: "other", label: "Other old SMS", sub: `${sets.oldOther.length.toLocaleString("en-IN")} legitimate and promotional; orange bins go to Claude`, items: sets.oldOther }} />
        </div>

        <div className="flex flex-wrap items-center justify-between gap-4 border-t pt-5">
          <p className="max-w-3xl text-sm leading-relaxed" aria-live="polite">
            {off ? <>With no band, the baseline decides alone. Claude sees</> : <>With the band at <strong className="font-semibold tabular">{fmtBand(band)}</strong> and {RUNS[run].label}, Claude sees</>}{" "}
            <strong className="font-semibold tabular">{pct(old.share, 1)}</strong> of traffic and the desk catches{" "}
            <strong className="font-semibold tabular">{fresh.caught} of {fresh.phishing}</strong> new scams for{" "}
            <strong className="font-semibold tabular">{inr(old.perMonth)} a month</strong>.
          </p>
          <div className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-muted-foreground">
            <span className="inline-flex items-center gap-1.5"><span className="size-2.5 rounded-full bg-good" />Scam caught</span>
            <span className="inline-flex items-center gap-1.5"><span className="size-2.5 rounded-full border-[1.75px] border-bad" />Scam missed or false alarm</span>
            <span className="inline-flex items-center gap-1.5"><span className="size-2.5 rounded-full bg-foreground/25" />Normal, handled right</span>
            <span className="inline-flex items-center gap-1.5"><span className="h-2.5 w-4 rounded-sm border border-dashed border-foreground/40" />Case&apos;s band</span>
          </div>
        </div>
      </div>

      <div className="mt-4 grid gap-4 md:grid-cols-2">
        <EdgeChart title="2026 scams caught, by lower edge" data={curve} y="recall" color={color} at={band[0]} here={fresh.recall}
          hi={hiDeferred} fmt={(v) => pct(v)} refY={base.fresh.recall} refLabel={`Baseline alone, ${pct(base.fresh.recall)}`} />
        <EdgeChart title="Monthly bill, by lower edge" data={curve} y="bill" color={color} at={band[0]} here={old.perMonth}
          hi={hiDeferred} fmt={(v) => inr(v)} axisFmt={inrShort} />
      </div>
    </div>
  )
}

function EdgeChart({ title, data, y, color, at, here, hi, fmt, axisFmt, refY, refLabel }: {
  title: string; data: { lo: number; recall: number; bill: number }[]; y: "recall" | "bill"; color: string; at: number; here: number; hi: number
  fmt: (v: number) => string; axisFmt?: (v: number) => string; refY?: number; refLabel?: string
}) {
  const config = { [y]: { label: title, color } } satisfies ChartConfig
  const max = y === "recall" ? 1 : Math.max(...data.map((d) => d.bill)) * 1.1
  return (
    <div className="card-soft grid gap-3 p-5">
      <div className="flex items-baseline justify-between gap-3">
        <h3 className="text-sm font-semibold tracking-tight">{title}</h3>
        <span className="text-xs text-muted-foreground tabular">upper edge {hi.toFixed(2)}</span>
      </div>
      <ChartContainer config={config} className={cn("chart-quiet aspect-auto h-[220px] w-full")}>
        <LineChart data={data} margin={{ top: 28, right: 20, left: 0, bottom: 0 }}>
          <CartesianGrid vertical={false} />
          <XAxis type="number" dataKey="lo" scale="sqrt" domain={[0, hi]} ticks={[0, 0.01, 0.05, 0.1, 0.2, 0.4, 0.8].filter((t) => t <= hi)}
            tickLine={false} axisLine={false} tickMargin={8} />
          <YAxis domain={[0, max]} tickFormatter={(v) => (axisFmt ?? ((x: number) => pct(x)))(Number(v))} tickLine={false} axisLine={false} width={48}
            ticks={y === "recall" ? [0, 0.25, 0.5, 0.75, 1] : undefined} />
          {refY !== undefined && <ReferenceLine y={refY} stroke="var(--muted-foreground)" strokeDasharray="4 4"
            label={{ value: refLabel, position: "insideBottomRight", fontSize: 11, fill: "var(--muted-foreground)" }} />}
          <ChartTooltip cursor={{ stroke: "var(--border)" }} content={({ active, payload }) => {
            const d = active && payload?.[0]?.payload as ({ lo: number } & Record<string, number>) | undefined
            if (!d) return null
            return <div className="rounded-lg border bg-background px-3 py-2 text-xs shadow-lg tabular">Lower edge {d.lo.toFixed(3)}: <strong>{fmt(d[y])}</strong></div>
          }} />
          <Line dataKey={y} type="stepAfter" stroke={color} strokeWidth={2} dot={false} isAnimationActive={false} />
          <ReferenceLine x={at} stroke="var(--foreground)" strokeOpacity={0.25} />
          <ReferenceDot x={at} y={here} r={5} fill={color} stroke="#fff" strokeWidth={2}
            label={{ value: fmt(here), position: y === "bill" ? "right" : "top", offset: 10, fontSize: 12, fontWeight: 600, fill: "var(--foreground)" }} />
        </LineChart>
      </ChartContainer>
    </div>
  )
}
