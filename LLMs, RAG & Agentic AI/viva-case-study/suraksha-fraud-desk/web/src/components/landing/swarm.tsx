"use client"

import { useEffect, useMemo, useRef, useState } from "react"
import { cn } from "cn"
import { Verdict } from "@/components/site/bits"
import type { Band, Label, LabRow } from "@/lib/runs"

export const SWARM_MARGIN = { l: 12, r: 12 }
const TICKS = [0, 0.01, 0.05, 0.1, 0.2, 0.4, 0.6, 0.8, 1]

type SwarmRow = { key: string; label: string; sub: string; items: LabRow[] }
type Final = (r: LabRow) => Label | null

export function useWidth<T extends HTMLElement>() {
  const ref = useRef<T>(null)
  const [w, setW] = useState(0)
  useEffect(() => {
    const el = ref.current
    if (!el) return
    const ro = new ResizeObserver(([e]) => setW(Math.round(e.contentRect.width)))
    ro.observe(el)
    return () => ro.disconnect()
  }, [])
  return [ref, w] as const
}

// beeswarm: each dot takes the y nearest the axis that does not overlap a dot already placed
function dodge(xs: number[], r: number) {
  const ys = new Array<number>(xs.length).fill(0)
  const order = xs.map((_, i) => i).sort((a, b) => xs[a] - xs[b])
  const placed: number[] = []
  const d = 2 * r + 0.8, d2 = d * d
  for (const i of order) {
    const near = placed.filter((j) => Math.abs(xs[j] - xs[i]) < d)
    const cands = [0]
    for (const j of near) {
      const dy = Math.sqrt(Math.max(0, d2 - (xs[j] - xs[i]) ** 2))
      cands.push(ys[j] + dy, ys[j] - dy)
    }
    cands.sort((a, b) => Math.abs(a) - Math.abs(b))
    ys[i] = cands.find((y) => near.every((j) => (xs[j] - xs[i]) ** 2 + (ys[j] - y) ** 2 >= d2 - 1e-6)) ?? 0
    placed.push(i)
  }
  return ys
}

/** Every 2026 message and every old phishing SMS as a dot at its baseline score, coloured by the cascade's outcome. */
export function Swarm({ width, rows, hist, band, caseBand, finalOf, decidedBy }: {
  width: number; rows: SwarmRow[]; hist: SwarmRow; band: Band; caseBand: Band; finalOf: Final; decidedBy: (r: LabRow) => string
}) {
  const [hover, setHover] = useState<{ row: LabRow; x: number; y: number } | null>(null)
  const narrow = width < 640
  const r = narrow ? 3 : 4
  const inner = Math.max(10, width - SWARM_MARGIN.l - SWARM_MARGIN.r)
  const x = (p: number) => SWARM_MARGIN.l + Math.sqrt(Math.max(0, Math.min(1, p))) * inner

  const layout = useMemo(() => {
    let top = 8
    const out = []
    for (const row of rows) {
      const xs = row.items.map((it) => x(it.p[0]))
      const ys = dodge(xs, r)
      const ext = Math.max(r, ...ys.map((y) => Math.abs(y) + r))
      const labelY = top
      const cy = top + 30 + ext
      top = cy + ext + 18
      out.push({ ...row, labelY, dots: row.items.map((it, i) => ({ it, x: xs[i], y: cy + ys[i] })) })
    }
    // the 1,000-odd other old SMS as a histogram: square-root bar heights so the small bins still show
    const nb = narrow ? 36 : 60
    const counts = new Array<number>(nb).fill(0)
    for (const it of hist.items) counts[Math.min(nb - 1, Math.floor(Math.sqrt(it.p[0]) * nb))]++
    const hTop = top + 30, hH = 54
    const maxC = Math.max(...counts)
    const bars = counts.map((c, i) => ({ i, c, x0: SWARM_MARGIN.l + (i / nb) * inner, w: inner / nb, h: c ? Math.max(1.5, Math.sqrt(c / maxC) * hH) : 0, mid: ((i + 0.5) / nb) ** 2 }))
    const axisY = hTop + hH + 6
    return { rows: out, histLabelY: top, hTop, hH, bars, axisY, height: axisY + 30 }
  }, [rows, hist, width]) // eslint-disable-line react-hooks/exhaustive-deps

  if (!width) return <div className="h-[520px]" />
  const [lo, hi] = band
  const ticks = narrow ? [0, 0.05, 0.2, 0.5, 0.8, 1] : TICKS

  return (
    <div className="relative" onMouseLeave={() => setHover(null)}>
      <svg width={width} height={layout.height} className="block overflow-visible" role="img"
        aria-label={`Messages by baseline phishing score; band ${lo.toFixed(2)} to ${hi.toFixed(2)} goes to Claude`}>
        {/* the band, and the case's band as a dashed bracket */}
        <rect x={x(lo)} y={0} width={Math.max(0, x(hi) - x(lo))} height={layout.axisY} className="fill-foreground/[0.045] transition-all duration-150" />
        <rect x={x(caseBand[0])} y={1} width={x(caseBand[1]) - x(caseBand[0])} height={layout.axisY - 2} rx={6} fill="none" stroke="currentColor" strokeOpacity={0.3} strokeDasharray="4 5" />
        {[lo, hi].map((v, k) => <line key={k} x1={x(v)} x2={x(v)} y1={0} y2={layout.axisY} className="stroke-foreground" strokeWidth={1.5} />)}

        {layout.rows.map((row) => (
          <g key={row.key}>
            <text x={SWARM_MARGIN.l} y={row.labelY + 11} className="fill-foreground text-[12px] font-semibold" paintOrder="stroke" stroke="var(--background)" strokeWidth={4}>{row.label}</text>
            <text x={SWARM_MARGIN.l} y={row.labelY + 26} className="fill-muted-foreground text-[11px]" paintOrder="stroke" stroke="var(--background)" strokeWidth={4}>{row.sub}</text>
            {row.dots.map((d) => {
              const fin = finalOf(d.it)
              const scam = d.it.y === "phishing"
              const ok = scam ? fin === "phishing" : fin !== "phishing"
              const plain = !scam && ok
              return (
                <circle key={d.it.id} cx={d.x} cy={d.y} r={r}
                  className={cn("cursor-pointer transition-[fill,stroke] duration-200", plain ? "fill-foreground/25 stroke-background" : ok ? "fill-good stroke-background" : "fill-background stroke-bad")}
                  strokeWidth={ok || plain ? 1 : 1.75}
                  onMouseEnter={() => setHover({ row: d.it, x: d.x, y: d.y })} />
              )
            })}
          </g>
        ))}

        <text x={SWARM_MARGIN.l} y={layout.histLabelY + 11} className="fill-foreground text-[12px] font-semibold" paintOrder="stroke" stroke="var(--background)" strokeWidth={4}>{hist.label}</text>
        <text x={SWARM_MARGIN.l} y={layout.histLabelY + 26} className="fill-muted-foreground text-[11px]" paintOrder="stroke" stroke="var(--background)" strokeWidth={4}>{hist.sub}</text>
        {layout.bars.map((b) => b.h > 0 && (
          <rect key={b.i} x={b.x0 + 0.5} width={Math.max(1, b.w - 1)} y={layout.hTop + layout.hH - b.h} height={b.h} rx={1}
            className={cn("transition-[fill] duration-200", b.mid >= lo && b.mid <= hi ? "fill-haiku/80" : "fill-foreground/20")} />
        ))}

        <line x1={SWARM_MARGIN.l} x2={width - SWARM_MARGIN.r} y1={layout.axisY} y2={layout.axisY} className="stroke-border" />
        {ticks.map((t) => (
          <g key={t} transform={`translate(${x(t)},${layout.axisY})`}>
            <line y2={5} className="stroke-border" />
            <text y={18} textAnchor="middle" className="fill-muted-foreground text-[10px] tabular">{t}</text>
          </g>
        ))}
      </svg>
      {hover && (
        <div className="pointer-events-none absolute z-10 w-72 rounded-xl border bg-background p-3 text-xs shadow-xl"
          style={{ left: Math.min(Math.max(0, hover.x - 144), width - 288), top: hover.y + 12 }}>
          <div className="mb-1.5 flex items-center justify-between gap-2 text-muted-foreground">
            <span>{hover.row.set === "test" ? "Old SMS" : "2026 message"}, true box: {hover.row.y}</span>
            <span className="font-mono tabular text-foreground">{hover.row.p[0].toFixed(3)}</span>
          </div>
          {hover.row.text && <p className="mb-2 line-clamp-4 leading-snug text-foreground">{hover.row.text}</p>}
          <div className="flex items-center justify-between gap-2">
            <span className="text-muted-foreground">Answer from {decidedBy(hover.row)}</span>
            <Verdict label={finalOf(hover.row)} />
          </div>
        </div>
      )}
    </div>
  )
}
