// Everything the site shows that was measured in Python: written by `python3.12 run_all.py` into public/data/.
import tests from "../../public/data/tests.json"
import bench from "../../public/data/benchmark.json"
import insights from "../../public/data/sample_chat_insights.json"

export type TestRow = { id: string; outcome: string; seconds: number; doc: string }
export type BenchRow = { algorithm: "manacher" | "expand_around_centre"; input: "worst" | "laugh" | "random"; n: number; seconds: number; comparisons: number }
export type ChatRow = { message: string; rule: string; start: number; end: number; palindrome: string; letters: number; compared: string }

export const testReport = tests as { summary: { total: number; passed: number; failed: number; skipped: number; seconds: number }; tests: TestRow[] }
export const benchmark = bench as { python: string; rows: BenchRow[] }
export const chat = insights as unknown as Record<"letters" | "exact", {
  messages: number; with_palindrome: number; min_letters: number; share: number; top: ChatRow[]; rows: ChatRow[]
  length_histogram: Record<string, number>
}>

export function benchPoint(algorithm: BenchRow["algorithm"], input: BenchRow["input"], n: number) {
  return benchmark.rows.find((r) => r.algorithm === algorithm && r.input === input && r.n === n)
}

export const int = (x: number) => new Intl.NumberFormat("en-US").format(x)
export function ms(seconds: number) {
  const x = seconds * 1000
  if (x < 1) return `${x.toFixed(2)} ms`
  if (x < 1000) return `${x < 10 ? x.toFixed(1) : Math.round(x)} ms`
  return `${(x / 1000).toFixed(2)} s`
}
