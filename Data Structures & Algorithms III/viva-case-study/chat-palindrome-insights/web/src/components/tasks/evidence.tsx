"use client"

import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from "react"
import { Accordion as A } from "radix-ui"
import { CaretDownIcon } from "@phosphor-icons/react/ssr"

export const OPEN_EVENT = "evidence:open"

/** Opens a collapsible evidence panel anywhere on the page, and scrolls to it. */
export function openEvidence(id: string) {
  history.replaceState(null, "", `#${id}`)
  window.dispatchEvent(new CustomEvent(OPEN_EVENT, { detail: id }))
}

const OpenCtx = createContext<(id: string) => void>(() => {})

/** The supporting material under one question: any number of panels can be open at once. */
export function EvidenceGroup({ children }: { children: ReactNode }) {
  const [value, setValue] = useState<string[]>([])
  const open = useCallback((id: string) => setValue((v) => (v.includes(id) ? v : [...v, id])), [])
  return (
    <OpenCtx.Provider value={open}>
      <A.Root type="multiple" value={value} onValueChange={setValue} className="grid gap-2">{children}</A.Root>
    </OpenCtx.Provider>
  )
}

export function Evidence({ id, title, hint, icon, children }: { id: string; title: string; hint?: string; icon?: ReactNode; children: ReactNode }) {
  const open = useContext(OpenCtx)
  useEffect(() => {
    const go = (target: string) => {
      if (target !== id) return
      open(id)
      setTimeout(() => document.getElementById(id)?.scrollIntoView({ behavior: "smooth", block: "start" }), 80)
    }
    const fromHash = () => go(decodeURIComponent(location.hash.slice(1)))
    const fromEvent = (e: Event) => go((e as CustomEvent<string>).detail)
    fromHash()
    window.addEventListener("hashchange", fromHash)
    window.addEventListener(OPEN_EVENT, fromEvent)
    return () => {
      window.removeEventListener("hashchange", fromHash)
      window.removeEventListener(OPEN_EVENT, fromEvent)
    }
  }, [id, open])

  return (
    <A.Item value={id} id={id} className="scroll-mt-24 overflow-hidden rounded-xl border bg-card transition-shadow data-[state=open]:shadow-[0_1px_2px_rgb(0_0_0/0.04),0_8px_24px_-12px_rgb(0_0_0/0.12)]">
      <A.Header className="flex">
        <A.Trigger className="group flex flex-1 items-center gap-3.5 px-4 py-3 text-left outline-none transition-colors hover:bg-subtle focus-visible:bg-subtle focus-visible:ring-3 focus-visible:ring-ring/40 focus-visible:ring-inset sm:px-5">
          {icon && (
            <span className="grid size-8 shrink-0 place-items-center rounded-lg border bg-background text-muted-foreground transition-colors group-data-[state=open]:border-foreground group-data-[state=open]:bg-foreground group-data-[state=open]:text-background [&_svg]:size-4">
              {icon}
            </span>
          )}
          <span className="grid min-w-0 flex-1 gap-0.5">
            <span className="text-[15px] font-medium tracking-tight">{title}</span>
            {hint && <span className="text-[13px] leading-snug text-muted-foreground">{hint}</span>}
          </span>
          <span className="hidden text-xs text-muted-foreground sm:inline group-data-[state=open]:hidden">Open</span>
          <span className="hidden text-xs text-muted-foreground group-data-[state=open]:sm:inline">Close</span>
          <CaretDownIcon className="size-4 shrink-0 text-muted-foreground transition-transform duration-200 group-data-[state=open]:rotate-180" />
        </A.Trigger>
      </A.Header>
      <A.Content className="overflow-hidden data-[state=closed]:animate-accordion-up data-[state=open]:animate-accordion-down">
        <div className="border-t px-4 py-5 sm:px-6 sm:py-6">{children}</div>
      </A.Content>
    </A.Item>
  )
}
