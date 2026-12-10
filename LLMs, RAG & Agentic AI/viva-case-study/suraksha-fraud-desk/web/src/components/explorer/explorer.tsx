"use client"

import { Fragment, useDeferredValue, useEffect, useMemo, useState } from "react"
import { useRouter, useSearchParams } from "next/navigation"
import { AnimatePresence, motion } from "motion/react"
import { CaretDownIcon, CircleNotchIcon, MagnifyingGlassIcon, XIcon } from "@phosphor-icons/react/ssr"
import { cn } from "cn"
import { Outcome, Swatch, Verdict } from "@/components/site/bits"
import { int } from "@/lib/format"
import { LABELS, LLM_KEYS, RUNS, SOURCES, answer, type Label, type Message, type RunKey } from "@/lib/runs"

const PAGE = 50
type SetFilter = "all" | "test" | "new_scam"

function Select<T extends string>({ label, value, onChange, options }: { label: string; value: T; onChange: (v: T) => void; options: [T, string][] }) {
  return (
    <label className="relative inline-flex items-center">
      <span className="sr-only">{label}</span>
      <select value={value} onChange={(e) => onChange(e.target.value as T)}
        className="h-9 appearance-none rounded-lg border bg-background pr-8 pl-3 text-sm outline-none hover:bg-subtle focus-visible:ring-3 focus-visible:ring-ring">
        {options.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
      </select>
      <CaretDownIcon className="pointer-events-none absolute right-2.5 size-3.5 text-muted-foreground" />
    </label>
  )
}

export function Explorer() {
  const params = useSearchParams()
  const router = useRouter()
  const [rows, setRows] = useState<Message[] | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [q, setQ] = useState("")
  const [set, setSet] = useState<SetFilter>((params.get("set") as SetFilter) || "all")
  const [truth, setTruth] = useState<Label | "all">((params.get("truth") as Label) || "all")
  const [disagree, setDisagree] = useState(false)
  const [open, setOpen] = useState<string | null>(null)
  const cellRun = params.get("run") as RunKey | null
  const cellAnswer = params.get("answer") as Label | null
  const query = useDeferredValue(q.trim().toLowerCase())

  useEffect(() => {
    fetch("/data/messages.json").then((r) => (r.ok ? r.json() : Promise.reject(new Error(`HTTP ${r.status}`))))
      .then((j: { rows: Message[] }) => setRows(j.rows), (e) => setError(String(e)))
  }, [])
  // the page length resets whenever the filters change
  const sig = [query, set, truth, disagree, cellRun, cellAnswer].join("|")
  const [page, setPage] = useState({ sig, n: PAGE })
  const limit = page.sig === sig ? page.n : PAGE

  const shown = useMemo(() => (rows ?? []).filter((r) => {
    if (set !== "all" && r.set !== set) return false
    if (truth !== "all" && r.y !== truth) return false
    if (cellRun && cellAnswer && answer(r, cellRun) !== cellAnswer) return false
    if (disagree && new Set([r.lr, ...LLM_KEYS.map((k) => r[k]?.[0])]).size < 2) return false
    return !query || r.text.toLowerCase().includes(query)
  }), [rows, set, truth, disagree, cellRun, cellAnswer, query])

  const clearCell = () => router.replace("/explorer/", { scroll: false })

  return (
    <div className="mt-10 grid gap-4">
      <div className="flex flex-wrap items-center gap-2">
        <label className="relative flex min-w-64 flex-1 items-center">
          <span className="sr-only">Search messages</span>
          <MagnifyingGlassIcon className="pointer-events-none absolute left-3 size-4 text-muted-foreground" />
          <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search the text, for example: prize, turant, account"
            className="h-9 w-full rounded-lg border bg-background pr-3 pl-9 text-sm outline-none transition-shadow focus:border-foreground/30 focus:ring-4 focus:ring-foreground/5" />
        </label>
        <Select label="Set" value={set} onChange={setSet} options={[["all", "All sets"], ["test", "Old SMS"], ["new_scam", "2026 messages"]]} />
        <Select label="True box" value={truth} onChange={setTruth} options={[["all", "Any true box"], ...LABELS.map((l) => [l, `True: ${l}`] as [Label, string])]} />
        <button type="button" aria-pressed={disagree} onClick={() => setDisagree((v) => !v)}
          className="h-9 rounded-lg border px-3 text-sm text-muted-foreground transition-colors hover:text-foreground aria-pressed:border-foreground aria-pressed:bg-foreground aria-pressed:text-background">
          Models disagree
        </button>
      </div>

      <div className="flex flex-wrap items-center justify-between gap-3 text-sm text-muted-foreground" aria-live="polite">
        <span>{rows ? <><strong className="font-semibold text-foreground tabular">{int(shown.length)}</strong> of {int(rows.length)} messages</> : "Loading…"}</span>
        {cellRun && cellAnswer && (
          <button type="button" onClick={clearCell} className="inline-flex items-center gap-1.5 rounded-full border bg-background py-1 pr-2 pl-3 text-xs text-foreground hover:bg-muted">
            <Swatch run={cellRun} className="size-2" /> {RUNS[cellRun].label} answered {cellAnswer} <XIcon className="size-3.5" aria-label="Clear" />
          </button>
        )}
      </div>

      <div className="frame overflow-hidden">
        {error ? <p className="p-6 text-sm text-bad-ink">Could not load the messages ({error}).</p> : !rows ? (
          <p className="inline-flex items-center gap-2 p-6 text-sm text-muted-foreground"><CircleNotchIcon className="size-4 animate-spin" /> Loading 1,282 messages…</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[860px] text-left text-sm">
              <thead className="border-b bg-subtle text-xs text-muted-foreground">
                <tr>
                  <th scope="col" className="px-4 py-3 font-medium">Message</th>
                  <th scope="col" className="px-3 py-3 font-medium">True box</th>
                  <th scope="col" className="px-3 py-3 font-medium">Baseline score</th>
                  {(["lr", "hf", "of"] as RunKey[]).map((k) => (
                    <th key={k} scope="col" className="px-3 py-3 font-medium"><span className="inline-flex items-center gap-1.5"><Swatch run={k} className="size-2" />{RUNS[k].short}</span></th>
                  ))}
                  <th scope="col" className="w-8" />
                </tr>
              </thead>
              <tbody>
                {shown.slice(0, limit).map((r) => {
                  const isOpen = open === r.id
                  return (
                    <Fragment key={r.id}>
                      <tr onClick={() => setOpen(isOpen ? null : r.id)} aria-expanded={isOpen}
                        className={cn("cursor-pointer border-b align-top transition-colors hover:bg-subtle", isOpen && "bg-subtle")}>
                        <td className="max-w-md px-4 py-3">
                          <p className={cn("leading-snug", !isOpen && "line-clamp-2")}>{r.text}</p>
                          <p className="mt-1 text-xs text-muted-foreground">{r.set === "test" ? "Old SMS" : "2026"}{r.kind ? `, ${r.kind}` : ""}</p>
                        </td>
                        <td className="px-3 py-3"><Verdict label={r.y} /></td>
                        <td className="px-3 py-3">
                          <div className="flex items-center gap-2">
                            <span className="h-1.5 w-16 rounded-full bg-muted"><span className="block h-full rounded-full bg-foreground/70" style={{ width: `${r.p[0] * 100}%` }} /></span>
                            <span className="font-mono text-xs tabular">{r.p[0].toFixed(2)}</span>
                          </div>
                        </td>
                        {(["lr", "hf", "of"] as RunKey[]).map((k) => {
                          const a = answer(r, k)
                          return <td key={k} className="px-3 py-3"><span className={cn("inline-flex items-center gap-1.5 text-xs capitalize", a === r.y ? "text-foreground" : "font-medium text-bad-ink")}>
                            <span className={cn("size-1.5 rounded-full", a === r.y ? "bg-good" : "bg-bad")} />{a ?? "none"}</span></td>
                        })}
                        <td className="py-3 pr-4"><CaretDownIcon className={cn("size-4 text-muted-foreground transition-transform", isOpen && "rotate-180")} /></td>
                      </tr>
                      <AnimatePresence initial={false}>
                        {isOpen && (
                          <tr className="border-b bg-subtle">
                            <td colSpan={7} className="px-4 pb-4">
                              <motion.div initial={{ height: 0, opacity: 0 }} animate={{ height: "auto", opacity: 1 }} exit={{ height: 0, opacity: 0 }} className="overflow-hidden">
                                <div className="grid gap-2 pt-1 md:grid-cols-2">
                                  {LLM_KEYS.map((k) => (
                                    <div key={k} className="grid gap-1.5 rounded-xl border bg-background p-3">
                                      <div className="flex items-center justify-between gap-2">
                                        <span className="inline-flex items-center gap-1.5 text-xs font-medium"><Swatch run={k} className="size-2" />{RUNS[k].label}</span>
                                        <span className="flex items-center gap-2"><Verdict label={r[k]?.[0]} /><Outcome truth={r.y} answer={r[k]?.[0]} /></span>
                                      </div>
                                      <p className="text-[13px] leading-snug text-muted-foreground">{r[k]?.[1] ?? "No answer recorded."}</p>
                                    </div>
                                  ))}
                                </div>
                                <p className="mt-3 text-xs text-muted-foreground">
                                  Source: {SOURCES[r.src] ?? r.src}. Baseline probabilities: phishing {r.p[0].toFixed(3)}, legitimate {r.p[1].toFixed(3)}, promotional {r.p[2].toFixed(3)}.
                                </p>
                              </motion.div>
                            </td>
                          </tr>
                        )}
                      </AnimatePresence>
                    </Fragment>
                  )
                })}
                {shown.length === 0 && (
                  <tr><td colSpan={7} className="px-4 py-12 text-center text-sm text-muted-foreground">No message matches. Clear a filter or the search.</td></tr>
                )}
              </tbody>
            </table>
          </div>
        )}
      </div>
      {rows && shown.length > limit && (
        <button type="button" onClick={() => setPage({ sig, n: limit + PAGE })} className="mx-auto h-9 rounded-full border px-4 text-sm hover:bg-muted">
          Show {Math.min(PAGE, shown.length - limit)} more
        </button>
      )}
    </div>
  )
}
