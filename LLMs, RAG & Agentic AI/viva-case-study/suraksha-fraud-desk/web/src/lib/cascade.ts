// Typed doors into the JavaScript ports in ml/ (kept as plain .js so tests/parity.test.mjs can run them in Node
// against sklearn's numbers without a build step).
import { evaluate } from "./ml/cascade.js"
import type { Band, CascadeCosts, Label, LabRow, LlmKey } from "./runs"

export type CascadeResult = {
  share: number
  routed: number
  macroF1: number
  recall: number
  caught: number
  phishing: number
  perMillion: number
  perMonth: number
  outcomes: { row: LabRow; routed: boolean; final: Label | null }[]
}

export function runCascade(rows: LabRow[], run: LlmKey, band: Band, costs: CascadeCosts): CascadeResult {
  return evaluate(rows, run, band, costs.llmPerMillion[run], costs.lrPerMillion, costs.monthly) as CascadeResult
}

export const inBand = (p: number, [lo, hi]: Band) => p >= lo && p <= hi
