"use client"

import { useState } from "react"
import { CheckIcon, CopyIcon } from "@phosphor-icons/react/ssr"

export function CopyPrompt({ text }: { text: string }) {
  const [done, setDone] = useState(false)
  return (
    <button type="button" onClick={async () => { await navigator.clipboard.writeText(text).catch(() => {}); setDone(true); setTimeout(() => setDone(false), 1600) }}
      className="inline-flex items-center gap-1.5 rounded-md border bg-background px-2 py-1 text-xs hover:bg-muted">
      {done ? <CheckIcon weight="bold" className="size-3.5 text-good-ink" /> : <CopyIcon className="size-3.5" />}{done ? "Copied" : "Copy prompt"}
    </button>
  )
}
