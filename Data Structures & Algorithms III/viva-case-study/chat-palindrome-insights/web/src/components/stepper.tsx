"use client"

import { useEffect, useMemo, useState } from "react"
import { ArrowCounterClockwiseIcon, CaretLeftIcon, CaretRightIcon, PauseIcon, PlayIcon } from "@phosphor-icons/react/ssr"
import { cn } from "cn"
import { Button } from "@/components/ui/button"
import { isSep, longest, radii } from "@/lib/palindrome"

const MAX = 24

/** Manacher one position at a time: the transformed string, p[], the mirror, the centre and the right edge. */
export function Stepper() {
  const [text, setText] = useState("abaxabaxabb")
  const chars = useMemo(() => Array.from(text).slice(0, MAX), [text])
  const run = useMemo(() => radii(chars, { trace: true }), [chars])
  const best = useMemo(() => longest(chars), [chars])
  const [k, setK] = useState(0)
  const [playing, setPlaying] = useState(false)
  const total = run.steps.length

  useEffect(() => { setK(0); setPlaying(false) }, [text])
  useEffect(() => {
    if (!playing) return
    if (k >= total) { setPlaying(false); return }
    const id = setTimeout(() => setK((v) => v + 1), 950)
    return () => clearTimeout(id)
  }, [playing, k, total])

  const cur = k > 0 ? run.steps[k - 1] : null
  const done = k >= total
  const comparisons = run.steps.slice(0, k).reduce((a, s) => a + s.grown + 1, 0)
  const symbol = (i: number) => (i === 0 ? "^" : i === run.t.length - 1 ? "$" : isSep(run.t[i]) ? "#" : String(run.t[i]))
  const span = cur ? [cur.i - cur.radius, cur.i + cur.radius] : null

  return (
    <div className="grid gap-5">
      <div className="flex flex-wrap items-end gap-3">
        <label className="grid gap-1.5 text-sm font-medium">
          String to step through (exact rule, up to {MAX} characters)
          <input value={text} maxLength={MAX} onChange={(e) => setText(e.target.value)}
            className="h-9 w-72 rounded-lg border bg-background px-3 font-mono text-sm outline-none focus-visible:ring-3 focus-visible:ring-ring/40" />
        </label>
        <div className="flex flex-wrap gap-1.5">
          {["abaxabaxabb", "abba", "hahahaha", "racecar", "abacdc"].map((s) => (
            <button key={s} type="button" onClick={() => setText(s)} className="rounded-full border px-2.5 py-1 font-mono text-xs hover:bg-muted">{s}</button>
          ))}
        </div>
      </div>

      <div className="overflow-x-auto rounded-xl border bg-subtle p-3">
        <div className="grid w-max gap-1" style={{ gridTemplateColumns: `4.5rem repeat(${run.t.length}, 2.25rem)` }}>
          <span className="self-center text-[11px] text-muted-foreground">i</span>
          {run.t.map((_, i) => (
            <span key={`i${i}`} className="text-center font-mono text-[10px] text-muted-foreground">{i}</span>
          ))}
          <span className="self-center text-[11px] text-muted-foreground">t[i]</span>
          {run.t.map((_, i) => {
            const isCur = cur?.i === i
            const isMirror = cur?.inside && cur.mirror === i
            const inSpan = span && i >= span[0] && i <= span[1]
            return (
              <span key={`t${i}`} className={cn(
                "relative grid h-10 place-items-center rounded-md border font-mono text-sm transition-colors",
                isSep(run.t[i]) || i === 0 || i === run.t.length - 1 ? "text-muted-foreground" : "font-semibold",
                inSpan ? "border-man/40 bg-man/12" : "bg-background",
                isCur && "border-foreground bg-foreground text-background",
                isMirror && "ring-2 ring-mirror ring-offset-1",
              )}>
                {symbol(i)}
                {cur && cur.right > 0 && cur.centre === i && <span className="absolute -top-2.5 rounded bg-man px-1 text-[9px] leading-tight font-semibold text-white">C</span>}
                {cur && cur.right === i && i > 0 && <span className="absolute -bottom-2.5 rounded bg-exp px-1 text-[9px] leading-tight font-semibold text-white">R</span>}
              </span>
            )
          })}
          <span className="self-center text-[11px] text-muted-foreground">p[i]</span>
          {run.t.map((_, i) => (
            <span key={`p${i}`} className={cn("grid h-8 place-items-center rounded-md font-mono text-sm tabular",
              cur && i <= cur.i ? "text-foreground" : "text-muted-foreground/40", cur?.i === i && "font-bold")}>
              {cur && i <= cur.i && i > 0 ? run.p[i] : "·"}
            </span>
          ))}
        </div>
      </div>

      <div className="grid gap-3 rounded-xl border bg-background p-4 text-[15px] leading-relaxed text-muted-foreground [&_strong]:font-medium [&_strong]:text-foreground">
        {!cur && <p>Press <strong>Next</strong> or <strong>Play</strong>. Position i goes left to right over the transformed string; <strong>C</strong> is the centre and <strong>R</strong> the right edge of the palindrome that reaches furthest right so far.</p>}
        {cur && (
          <>
            <p>
              <strong>i = {cur.i}</strong> ({symbol(cur.i)}).{" "}
              {cur.inside
                ? <>It lies inside the palindrome centred at {cur.centre} that reaches {cur.right}. Its <span className="font-medium text-mirror">mirror</span> is 2·{cur.centre} − {cur.i} = <strong>{cur.mirror}</strong>, where p = {run.p[cur.mirror ?? 0]}, so p[{cur.i}] starts at min({cur.right} − {cur.i}, {run.p[cur.mirror ?? 0]}) = <strong>{cur.reused}</strong> without comparing anything.</>
                : <>It is not inside the furthest-reaching palindrome (right edge {cur.right}), so p[{cur.i}] starts at 0.</>}
            </p>
            <p>
              {cur.grown > 0 ? <>Then <strong>{cur.grown}</strong> successful comparison{cur.grown > 1 ? "s" : ""} grow it to <strong>p[{cur.i}] = {cur.radius}</strong>, and one comparison fails.</>
                : <>The first comparison fails, so <strong>p[{cur.i}] = {cur.radius}</strong>.</>}
              {cur.moved && <> It now reaches {cur.i + cur.radius}, past the old edge {cur.right}, so position {cur.i} becomes the new centre and {cur.i + cur.radius} the new right edge.</>}
            </p>
          </>
        )}
        {done && best.length > 0 && (
          <p className="rounded-lg bg-subtle px-3 py-2">
            <strong>Done.</strong> The largest radius is p[{2 * best.start + 1 + best.length}] = {best.length}, so start = ({2 * best.start + 1 + best.length} − 1 − {best.length}) / 2 = <strong>{best.start}</strong> and end = start + {best.length} − 1 = <strong>{best.end}</strong>:
            {" "}<code className="font-mono text-foreground">{chars.slice(best.start, best.end + 1).join("")}</code>.
          </p>
        )}
        <p className="text-xs">Step {k} of {total} · comparisons so far <span className="font-mono tabular">{comparisons}</span> · bound 2(2n + 3) = <span className="font-mono tabular">{2 * run.t.length}</span></p>
      </div>

      <div className="flex flex-wrap items-center gap-2">
        <Button variant="outline" onClick={() => { setPlaying(false); setK((v) => Math.max(0, v - 1)) }} disabled={k === 0}><CaretLeftIcon /> Back</Button>
        <Button onClick={() => setPlaying((v) => !v)} disabled={done}>{playing ? <><PauseIcon /> Pause</> : <><PlayIcon /> Play</>}</Button>
        <Button variant="outline" onClick={() => { setPlaying(false); setK((v) => Math.min(total, v + 1)) }} disabled={done}>Next <CaretRightIcon /></Button>
        <Button variant="ghost" onClick={() => { setPlaying(false); setK(0) }}><ArrowCounterClockwiseIcon /> Reset</Button>
        <Button variant="ghost" onClick={() => { setPlaying(false); setK(total) }} disabled={done}>Jump to the end</Button>
      </div>
    </div>
  )
}
