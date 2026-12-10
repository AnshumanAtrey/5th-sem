"use client"

import { useEffect, useMemo, useRef, useState } from "react"
import { AnimatePresence, motion, useInView, useReducedMotion } from "motion/react"
import { ChartBarIcon, ChatTextIcon, PauseIcon, PlayIcon, RobotIcon, SkipForwardIcon } from "@phosphor-icons/react/ssr"
import { cn } from "cn"
import { Outcome, Verdict } from "@/components/site/bits"
import { ScoreRuler } from "./score-ruler"
import { inBand } from "@/lib/cascade"
import { SOURCES, type Band, type Label, type Message } from "@/lib/runs"

const DWELL = 5200

type Lane = { key: "case" | "ours"; name: string; band: Band; routed: boolean; answer: Label | null }


// the dataset's scam-type names use short forms; show each with its long form in brackets
const longKind = (k: string) => k.replace("KYC", "KYC (know your customer)").replace("OTP", "OTP (one-time password)").replace("UPI", "UPI (Unified Payments Interface)")

/** The product shot: reported messages from our data, scored by the baseline and decided under both bands. */
export function HeroDemo({ messages, caseBand, ourBand }: { messages: Message[]; caseBand: Band; ourBand: Band }) {
  const [i, setI] = useState(0)
  const [playing, setPlaying] = useState(true)
  const [seen, setSeen] = useState(() => new Set<number>([0]))
  const root = useRef<HTMLDivElement>(null)
  const visible = useInView(root, { amount: 0.3 })
  const reduce = useReducedMotion()
  const running = playing && visible && !reduce

  const lanesOf = (m: Message): Lane[] => (
    [{ key: "case", name: "Case's band", band: caseBand }, { key: "ours", name: "Our band", band: ourBand }] as const
  ).map((b) => {
    const routed = inBand(m.p[0], b.band)
    return { ...b, routed, answer: routed ? m.hf?.[0] ?? null : m.lr }
  })

  useEffect(() => {
    if (!running) return
    const t = setTimeout(() => go(i + 1), DWELL)
    return () => clearTimeout(t)
  }, [i, running]) // eslint-disable-line react-hooks/exhaustive-deps

  function go(n: number) {
    const next = (n + messages.length) % messages.length
    setI(next)
    setSeen((s) => (next === 0 ? new Set([0]) : new Set(s).add(next)))
  }

  // running tally of scams caught under each band, over the messages shown so far
  const tally = useMemo(() => {
    const t = { case: { scams: 0, caught: 0 }, ours: { scams: 0, caught: 0 } }
    for (const k of seen) {
      const m = messages[k]
      if (m.y !== "phishing") continue
      for (const l of lanesOf(m)) { t[l.key].scams++; if (l.answer === "phishing") t[l.key].caught++ }
    }
    return t
  }, [seen]) // eslint-disable-line react-hooks/exhaustive-deps

  const m = messages[i]
  const lanes = lanesOf(m)
  const routedAny = lanes.some((l) => l.routed)

  return (
    <div ref={root} className="frame relative mx-auto max-w-5xl overflow-hidden text-left">
      {/* window chrome */}
      <div className="flex items-center justify-between gap-3 border-b bg-subtle px-4 py-2.5">
        <div className="flex items-center gap-3">
          <span className="flex gap-1.5" aria-hidden>
            <span className="size-2.5 rounded-full bg-foreground/15" /><span className="size-2.5 rounded-full bg-foreground/15" /><span className="size-2.5 rounded-full bg-foreground/15" />
          </span>
          <span className="text-xs font-medium text-muted-foreground">Fraud desk <span className="text-foreground/30">/</span> Reported SMS</span>
        </div>
        <div className="flex items-center gap-1">
          <span className="mr-2 hidden items-center gap-1.5 text-xs text-muted-foreground sm:inline-flex">
            <span className={cn("size-1.5 rounded-full", running ? "animate-pulse bg-good" : "bg-foreground/30")} />
            {running ? "Replaying recorded answers" : "Paused"}
          </span>
          <button type="button" onClick={() => setPlaying((p) => !p)} aria-label={playing ? "Pause the replay" : "Play the replay"}
            className="grid size-7 place-items-center rounded-md text-muted-foreground hover:bg-muted hover:text-foreground">
            {playing ? <PauseIcon weight="fill" className="size-3.5" /> : <PlayIcon weight="fill" className="size-3.5" />}
          </button>
          <button type="button" onClick={() => go(i + 1)} aria-label="Next message"
            className="grid size-7 place-items-center rounded-md text-muted-foreground hover:bg-muted hover:text-foreground">
            <SkipForwardIcon weight="fill" className="size-3.5" />
          </button>
        </div>
      </div>

      <div className="grid md:grid-cols-[300px_1fr]">
        {/* inbox */}
        <ul className="hidden max-h-[468px] overflow-hidden border-r md:block" aria-label="Reported messages">
          {messages.map((msg, k) => {
            const ours = lanesOf(msg)[1]
            const done = seen.has(k)
            return (
              <li key={msg.id}>
                <button type="button" onClick={() => go(k)} aria-current={k === i}
                  className={cn("relative grid w-full gap-1 border-b px-4 py-3 text-left transition-colors", k === i ? "" : "hover:bg-subtle")}>
                  {k === i && <motion.span layoutId="inbox-active" className="absolute inset-0 -z-0 bg-muted" transition={{ type: "spring", stiffness: 400, damping: 34 }} />}
                  <span className="relative flex items-center justify-between gap-2 text-[11px] text-muted-foreground">
                    <span className="inline-flex items-center gap-1.5">
                      <ChatTextIcon className="size-3.5" />
                      {msg.set === "test" ? "Old SMS" : "2026"}{msg.kind ? `, ${longKind(msg.kind)}` : ""}
                    </span>
                    {done && <span aria-label={ours.answer === msg.y ? "right" : "wrong"} className={cn("size-1.5 rounded-full", ours.answer === msg.y ? "bg-good" : "bg-bad")} />}
                  </span>
                  <span className="relative line-clamp-2 text-[13px] leading-snug">{msg.text}</span>
                  {k === i && running && (
                    <motion.span key={`bar-${i}`} className="absolute bottom-0 left-0 h-0.5 bg-foreground" initial={{ width: "0%" }} animate={{ width: "100%" }}
                      transition={{ duration: DWELL / 1000, ease: "linear" }} />
                  )}
                </button>
              </li>
            )
          })}
        </ul>

        {/* detail */}
        <div className="grid min-h-[468px] content-start gap-5 p-5 sm:p-7">
          <AnimatePresence mode="wait">
            <motion.div key={m.id} className="grid gap-5" initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -6 }}
              transition={{ duration: 0.25, ease: "easeOut" }}>
              <div className="flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
                <span className="rounded-full bg-muted px-2 py-0.5 font-medium text-foreground">{m.set === "test" ? "Old SMS" : "2026 message"}</span>
                {m.kind && <span className="rounded-full bg-muted px-2 py-0.5">{longKind(m.kind)}</span>}
                <span>{SOURCES[m.src] ?? m.src}</span>
                <span className="ml-auto tabular md:hidden">{i + 1} / {messages.length}</span>
              </div>
              <p className="text-[15px] leading-relaxed text-pretty sm:text-base">{m.text}</p>

              <div className="grid gap-3 rounded-xl border bg-subtle p-4">
                <div className="flex items-baseline justify-between">
                  <span className="text-xs font-medium text-muted-foreground">Baseline&apos;s phishing score</span>
                  <span className="font-mono text-sm font-semibold tabular">{m.p[0].toFixed(3)}</span>
                </div>
                <ScoreRuler p={m.p[0]} caseBand={caseBand} ourBand={ourBand} />
              </div>

              <div className="grid gap-2">
                {lanes.map((l, k) => (
                  <motion.div key={l.key} initial={{ opacity: 0, x: -6 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: 0.35 + k * 0.15 }}
                    className="grid grid-cols-[1fr_auto] items-center gap-x-3 gap-y-1.5 rounded-xl border px-3.5 py-2.5 sm:grid-cols-[150px_140px_1fr_auto]">
                    <span className="text-[13px] font-medium">{l.name} <span className="font-normal text-muted-foreground tabular">{l.band[0].toFixed(2)}–{l.band[1].toFixed(2)}</span></span>
                    <span className={cn("inline-flex items-center gap-1.5 text-xs", l.routed ? "font-medium text-haiku" : "text-muted-foreground")}>
                      {l.routed ? <RobotIcon weight="fill" className="size-4" /> : <ChartBarIcon className="size-4" />}
                      {l.routed ? "Claude Haiku" : "Baseline decides"}
                    </span>
                    <Verdict label={l.answer} className="w-fit" />
                    <span className="justify-self-end"><Outcome truth={m.y} answer={l.answer} /></span>
                  </motion.div>
                ))}
              </div>

              <motion.p initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: 0.7 }} className="text-[13px] leading-relaxed text-muted-foreground">
                {routedAny && m.hf?.[1] ? <>Claude&apos;s reason: <q className="text-foreground">{m.hf[1]}</q></> : "Neither band sends this one to Claude: the baseline's word weights decide alone."}
              </motion.p>
            </motion.div>
          </AnimatePresence>
        </div>
      </div>

      <div className="grid grid-cols-2 border-t text-sm">
        {(["case", "ours"] as const).map((k) => (
          <div key={k} className={cn("flex items-center justify-between gap-3 px-5 py-3", k === "case" && "border-r")}>
            <span className="text-muted-foreground">{k === "case" ? "Case's band" : "Our band"}, scams caught</span>
            <span className="font-semibold tabular">{tally[k].caught} of {tally[k].scams}</span>
          </div>
        ))}
      </div>
    </div>
  )
}
