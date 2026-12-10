// The five classifiers we ran, their colours, and the shapes shared by server and client code.

export type Label = "phishing" | "legitimate" | "promotional"
export type LlmKey = "hz" | "hf" | "oz" | "of"
export type RunKey = "lr" | LlmKey
export type Band = [number, number]

export const LABELS: Label[] = ["phishing", "legitimate", "promotional"]
export const LLM_KEYS: LlmKey[] = ["hz", "hf", "oz", "of"]

export const RUNS: Record<RunKey, { label: string; short: string; family: "lr" | "haiku" | "opus"; mode?: "zero" | "few" }> = {
  lr: { label: "TF-IDF + logistic regression", short: "Baseline", family: "lr" },
  hz: { label: "Haiku 5.5 zero-shot", short: "Haiku zero", family: "haiku", mode: "zero" },
  hf: { label: "Haiku 5.5 few-shot", short: "Haiku few", family: "haiku", mode: "few" },
  oz: { label: "Opus 5.5 zero-shot", short: "Opus zero", family: "opus", mode: "zero" },
  of: { label: "Opus 5.5 few-shot", short: "Opus few", family: "opus", mode: "few" },
}

// the three machines' colours: validated categorical slots 1-3, always shown next to a name
export const COLOR = { lr: "#257de0", haiku: "#f47230", opus: "#00b894" } as const
export const runColor = (k: RunKey) => COLOR[RUNS[k].family]

export const RECOMMENDED: { run: LlmKey; band: Band } = { run: "hf", band: [0.05, 0.8] }
export const NEVER: Band = [2, 2] // a band no score can reach: the baseline decides everything

export const SOURCES: Record<string, string> = {
  mendeley_2022: "Mendeley SMS phishing set (2022)",
  scamshield_in_2026: "ScamShield-IN (June 2026)",
  bolewara_hinglish_2026: "Hinglish scam set (August 2026)",
}

// one message as the cascade sees it: phishing score, the truth, every machine's answer (and for most, the text)
export type LabRow = {
  id: string
  set: "test" | "new_scam"
  y: Label
  lr: Label
  p: number[]
  text?: string
  hz?: [Label, string?] | null
  hf?: [Label, string?] | null
  oz?: [Label, string?] | null
  of?: [Label, string?] | null
}

export type Message = Required<Pick<LabRow, "id" | "set" | "y" | "lr" | "p" | "text">> &
  Pick<LabRow, LlmKey> & { src: string; kind: string | null }

export type Usage = { key: LlmKey; model: string; calls: number; spent_usd: number; inr_per_million: number; inr_per_month: number; p95_ms: number }

export type CascadeCosts = { llmPerMillion: Record<LlmKey, number>; lrPerMillion: number; monthly: number }

export const answer = (row: LabRow, key: RunKey): Label | null => (key === "lr" ? row.lr : row[key]?.[0] ?? null)
