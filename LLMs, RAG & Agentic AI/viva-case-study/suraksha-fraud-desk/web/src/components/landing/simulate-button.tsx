"use client"

import { FlaskIcon } from "@phosphor-icons/react/ssr"
import { cn } from "cn"
import { Button } from "@/components/ui/button"
import { openEvidence } from "@/components/tasks/evidence"
import type { Band, LlmKey } from "@/lib/runs"

export type PresetEvent = CustomEvent<{ band: Band; run: LlmKey }>
export const PRESET_EVENT = "lab:preset"

// the lab sits in a collapsed panel and mounts only when opened, so a preset waits here until it does
let pending: { band: Band; run: LlmKey } | null = null
export function takePendingPreset() {
  const p = pending
  pending = null
  return p
}

/** Loads a plan into the cascade lab, opens the lab's panel and scrolls there. */
export function SimulateButton({ band, run, dark }: { band: Band; run: LlmKey; dark?: boolean }) {
  return (
    <Button variant={dark ? "secondary" : "outline"} size="lg" className={cn("mt-auto h-10 w-full rounded-full", dark && "bg-background text-foreground hover:bg-background/90")}
      onClick={() => {
        pending = { band, run }
        window.dispatchEvent(new CustomEvent(PRESET_EVENT, { detail: { band, run } }))
        openEvidence("lab")
      }}>
      <FlaskIcon data-icon="inline-start" /> Simulate in the lab
    </Button>
  )
}
