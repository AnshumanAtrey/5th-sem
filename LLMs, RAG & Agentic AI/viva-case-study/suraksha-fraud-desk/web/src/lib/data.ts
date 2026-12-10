// Server side only: reads the JSON that pipeline/step9_web_data.py writes to public/data/ at build time and
// derives everything the landing page shows, so no number in the copy is typed by hand.
import { readFileSync } from "node:fs"
import path from "node:path"
import { createModel, tokenize } from "./ml/tfidf.js"
import { confusion, macroF1, perClass, presentMacroF1 } from "./ml/metrics.js"
import { runCascade } from "./cascade"
import {
  LABELS, LLM_KEYS, NEVER, RECOMMENDED, RUNS, answer,
  type Band, type CascadeCosts, type Label, type LabRow, type LlmKey, type Message, type RunKey, type Usage,
} from "./runs"

type Model = { classes: Label[]; terms: string[]; idf: number[]; coef: number[][]; intercept: number[]; index: Map<string, number> }

const load = <T,>(name: string): T => JSON.parse(readFileSync(path.join(process.cwd(), "public", "data", `${name}.json`), "utf8"))

function build() {
  const messages = load<{ rows: Message[]; runs: Record<LlmKey, string> }>("messages")
  const summary = load<any>("summary") // eslint-disable-line @typescript-eslint/no-explicit-any
  const retrain = load<RetrainGrid>("retrain_grid")
  const model = createModel(load("baseline_model")) as Model

  const rows = messages.rows
  const byId = new Map(rows.map((r) => [r.id, r]))
  const test = rows.filter((r) => r.set === "test")
  const fresh = rows.filter((r) => r.set === "new_scam")
  const settings = summary.settings as { usd_inr: number; monthly_messages: number; lr_inr_per_million: number; case_band: Band }
  const usage = Object.fromEntries((summary.usage as Usage[]).map((u) => [u.key, u])) as Record<LlmKey, Usage>
  const costs: CascadeCosts = {
    llmPerMillion: Object.fromEntries(LLM_KEYS.map((k) => [k, usage[k].inr_per_million])) as Record<LlmKey, number>,
    lrPerMillion: settings.lr_inr_per_million,
    monthly: settings.monthly_messages,
  }
  const acc = Object.fromEntries(summary.accuracy_test.map((r: { model: string }) => [r.model, r]))
  const ns = Object.fromEntries(summary.new_scam.map((r: { model: string }) => [r.model, r]))
  const scams = fresh.filter((r) => r.y === "phishing")
  const normal = fresh.filter((r) => r.y !== "phishing")
  const lrMonthly = (settings.lr_inr_per_million * settings.monthly_messages) / 1e6

  const cascade = (run: LlmKey, b: Band) => {
    const old = runCascade(test, run, b, costs)
    const fr = runCascade(fresh, run, b, costs)
    const alarms = fr.outcomes.filter((o) => o.row.y !== "phishing" && o.final === "phishing").length
    return { bill: old.perMonth, share: old.share, f1: old.macroF1, recall: fr.recall, caught: fr.caught, scams: fr.phishing, alarms }
  }
  const rec = cascade(RECOMMENDED.run, RECOMMENDED.band)
  const caseCascade = cascade("hf", settings.case_band)

  // share of a set's words that are not in the baseline's vocabulary, so carry no weight at all
  const unknownShare = (set: Message[]) => {
    let total = 0, unknown = 0
    for (const r of set) {
      const t = tokenize(r.text) as string[]
      total += t.length
      unknown += t.filter((w) => !model.index.has(w)).length
    }
    return unknown / total
  }

  const spent = (summary.usage as Usage[]).reduce((a, u) => a + u.spent_usd, 0)
  const facts = {
    messages: rows.length,
    testCount: test.length,
    freshCount: fresh.length,
    scamCount: scams.length,
    normalCount: normal.length,
    trainCount: summary.data_summary.find((d: { set: string }) => d.set === "train").messages as number,
    lrNewRecall: ns["TF-IDF + LR"].phishing_recall_all as number,
    minLlmNewRecall: Math.min(...LLM_KEYS.map((k) => ns[messages.runs[k]].phishing_recall_all as number)),
    below02: scams.filter((r) => r.p[0] < 0.2).length,
    unknownNew: unknownShare(scams),
    unknownOld: unknownShare(test.filter((r) => r.y === "phishing")),
    lrMacro: acc["TF-IDF + LR"].macro_F1 as number,
    bestMacro: Math.max(...LLM_KEYS.map((k) => acc[messages.runs[k]].macro_F1 as number)),
    oldGap: (acc[messages.runs.oz].macro_F1 as number) - (acc["TF-IDF + LR"].macro_F1 as number),
    lrMonthly,
    lrP95: summary.baseline_ops.p95_ms as number,
    hfP95: usage.hf.p95_ms,
    calls: (summary.usage as Usage[]).reduce((a, u) => a + u.calls, 0),
    errors: (summary.usage as { errors: number }[]).reduce((a, u) => a + u.errors, 0),
    spendUsd: spent,
    spendInr: spent * settings.usd_inr,
    usdInr: settings.usd_inr,
    vocabulary: summary.baseline_ops.vocabulary_size as number,
    caseLlmMonthly: summary.case.costs.monthly_cost_llm_inr as number,
    caseCascade,
    rec,
    retrainBefore: retrain.before.recall_mean,
    retrainBest: cellOf(retrain, 10, 0).recall_mean,
    retrainNoisy: cellOf(retrain, 10, 0.25).recall_mean,
    retrainF1Min: Math.min(...retrain.cells.map((c) => c.f1_mean)),
    retrainF1Max: Math.max(...retrain.cells.map((c) => c.f1_mean)),
  }

  // the options a buyer would compare, as pricing tiers
  const single = (k: LlmKey) => ({ bill: usage[k].inr_per_month, recall: ns[messages.runs[k]].phishing_recall_all as number, f1: acc[messages.runs[k]].macro_F1 as number, share: 1 })
  const plans = [
    { key: "lr", name: "Baseline", tagline: "The case's one-day model on every message.", band: NEVER, run: "hf" as LlmKey,
      bill: lrMonthly, recall: facts.lrNewRecall, f1: facts.lrMacro, share: 0, p95: facts.lrP95,
      points: [["Runs in-house on one CPU (central processing unit) core", true], ["Explains itself with word weights", true], ["Knows only last year's words", false], ["Misses Hinglish KYC (know your customer) and UPI (Unified Payments Interface) scams", false]] as [string, boolean][] },
    { key: "case", name: "Case's cascade", tagline: "Claude only for scores between 0.20 and 0.80.", band: settings.case_band, run: "hf" as LlmKey,
      ...caseCascade, p95: usage.hf.p95_ms,
      points: [["Claude sees under 10% of traffic", true], ["Cheapest way to add an LLM (large language model)", true], ["Confident mistakes never reach Claude", false], [`Lets ${facts.below02} of ${facts.scamCount} new scams through`, false]] as [string, boolean][] },
    { key: "rec", name: "Recommended cascade", tagline: "Claude Haiku 5.5 for every score between 0.05 and 0.80.", band: RECOMMENDED.band, run: RECOMMENDED.run,
      ...rec, p95: usage.hf.p95_ms, recommended: true,
      points: [["Catches the confidently wrong scores too", true], ["Same recall as Opus in the band", true], ["Claude's reason shown to analysts", true], ["Weekly retrain on human-checked labels", true]] as [string, boolean][] },
    { key: "all", name: "Claude on everything", tagline: "Haiku 5.5 few-shot reads every message.", band: [0, 1] as Band, run: "hf" as LlmKey,
      ...single("hf"), p95: usage.hf.p95_ms,
      points: [["Highest recall on new scams", true], ["No training data needed", true], [`${Math.round(usage.hf.inr_per_month / rec.bill)}× the recommended bill`, false], ["Every SMS leaves the building", false]] as [string, boolean][] },
  ]
  const opusEverywhere = single("of")

  // every option on one chart: bill against recall
  const points = [
    { key: "lr", label: "Baseline alone", family: "lr", shape: "circle", bill: lrMonthly, recall: facts.lrNewRecall },
    ...LLM_KEYS.map((k) => ({ key: k, label: `${RUNS[k].label} on all`, family: RUNS[k].family, shape: "circle", bill: usage[k].inr_per_month, recall: ns[messages.runs[k]].phishing_recall_all as number })),
    { key: "c-case", label: "Case's band + Haiku", family: "haiku", shape: "diamond", bill: caseCascade.bill, recall: caseCascade.recall },
    { key: "c-rec", label: "Our band + Haiku", family: "haiku", shape: "diamond", bill: rec.bill, recall: rec.recall, highlight: true },
    { key: "c-opus", label: "Our band + Opus", family: "opus", shape: "diamond", ...pick(cascade("of", RECOMMENDED.band), ["bill", "recall"]) },
  ]

  // F1, precision, recall and confusion per run, on each set
  const runs: RunKey[] = ["lr", ...LLM_KEYS]
  const results = Object.fromEntries((["test", "new_scam"] as const).map((set) => {
    const part = set === "test" ? test : fresh
    const yTrue = part.map((r) => r.y)
    return [set, Object.fromEntries(runs.map((k) => {
      const yPred = part.map((r) => answer(r, k))
      return [k, {
        perClass: perClass(yTrue, yPred) as { label: Label; precision: number; recall: number; f1: number; support: number }[],
        macro: (set === "test" ? macroF1(yTrue, yPred) : presentMacroF1(yTrue, yPred)) as number,
        confusion: confusion(yTrue, yPred) as number[][],
      }]
    }))]
  })) as Record<"test" | "new_scam", Record<RunKey, RunResult>>

  // where the baseline puts new scams against old ones: share of each set per score bin
  const oldPhish = test.filter((r) => r.y === "phishing")
  const bins = Array.from({ length: 10 }, (_, i) => {
    const inBin = (r: Message) => r.p[0] >= i / 10 && (i === 9 ? r.p[0] <= 1 : r.p[0] < (i + 1) / 10)
    return { bin: `${(i / 10).toFixed(1)}`, x: i / 10 + 0.05, fresh: scams.filter(inBin).length / scams.length, old: oldPhish.filter(inBin).length / oldPhish.length,
      freshN: scams.filter(inBin).length, oldN: oldPhish.filter(inBin).length }
  })

  // what the baseline learned against what 2026 scams say
  const ph = model.classes.indexOf("phishing")
  const push = (j: number) => model.coef[ph][j] - model.coef.reduce((s, row, k) => (k === ph ? s : s + row[j]), 0) / (model.classes.length - 1)
  const learned = model.terms.map((t, j) => ({ word: t, push: push(j) })).sort((a, b) => b.push - a.push).slice(0, 10)
  const df = new Map<string, number>()
  for (const r of scams) for (const t of new Set(tokenize(r.text) as string[])) df.set(t, (df.get(t) || 0) + 1)
  const STOP = new Set(["to", "in", "is", "at", "be", "the", "of", "and", "for", "on", "your", "you", "will", "no", "me", "par", "ke", "hai", "se", "ko", "ki", "ka", "aur", "ho", "this", "it", "or", "an", "by", "with"])
  const said = [...df].filter(([w]) => !STOP.has(w) && !/^\d+$/.test(w)).sort((a, b) => b[1] - a[1]).slice(0, 10)
    .map(([w, n]) => ({ word: w, n, push: model.index.has(w) ? push(model.index.get(w)!) : null }))

  // compact rows for the cascade lab: no reasons, and text only where a dot can be hovered
  const labRows: LabRow[] = rows.map((r) => {
    const keep = r.set === "new_scam" || r.y === "phishing"
    const row: LabRow = { id: r.id, set: r.set, y: r.y, lr: r.lr, p: [Number(r.p[0].toFixed(5))] }
    if (keep) row.text = r.text
    for (const k of LLM_KEYS) row[k] = r[k] ? [r[k]![0]] : null
    return row
  })

  const PRESETS: [string, string][] = [
    ["new-0107", "Aadhaar block, Hinglish"], ["new-0037", "Customs and police"], ["new-0005", "Bank KYC (know your customer) scam"],
    ["new-0009", "OTP (one-time password) lure"], ["test-0551", "Old prize scam"], ["new-0080", "Genuine UPI (Unified Payments Interface) credit"], ["test-0328", "Old contest promo"],
  ]

  // the step-by-step inspector's examples, and the messages that show what the baseline sees against what Claude reads
  const INSPECT: [string, string][] = [
    ["new-0014", "UPI (Unified Payments Interface) request scam, Hinglish"], ["new-0002", "KBC (Kaun Banega Crorepati) lottery scam"], ["new-0036", "Bank KYC (know your customer) scam, Hinglish"],
    ["test-0551", "Old prize scam"], ["new-0080", "Genuine UPI (Unified Payments Interface) credit"], ["test-0328", "Old contest promo"],
  ]
  const readers = ["new-0014", "new-0036", "new-0080"].map((id) => byId.get(id)).filter((m): m is Message => !!m).map((m) => {
    const words = tokenize(m.text) as string[]
    return { message: m, seen: words.filter((w) => model.index.has(w)), unseen: words.filter((w) => !model.index.has(w)) }
  })

  return {
    facts,
    settings,
    costs,
    usage,
    plans,
    opusEverywhere,
    points,
    results,
    bins,
    learned,
    said,
    labRows,
    retrain,
    heroMessages: (summary.hero_ids as string[]).map((id) => byId.get(id)).filter((m): m is Message => !!m),
    presets: PRESETS.filter(([id]) => byId.has(id)).map(([id, label]) => ({ label, message: byId.get(id)! })),
    caseF1: summary.case.f1_table as { rank: number; model: string; phishing_F1: number; legitimate_F1: number; promotional_F1: number; macro_F1: number }[],
    caseCosts: summary.case.costs as { monthly_cost_lr_inr: number; monthly_cost_llm_inr: number; extra_phishing_caught_per_month: number; extra_cost_per_extra_catch_inr: number; monthly_cost_cascade_inr: number; cascade_share_to_llm: number },
    dataSummary: summary.data_summary as { set: string; messages: number; phishing: number; legitimate: number; promotional: number }[],
    prompt: summary.prompt.definitions as string,
    latency: [
      { key: "lr", label: "TF-IDF + LR", ms: facts.lrP95, note: "one CPU core" },
      { key: "hf", label: "Haiku 5.5 few-shot", ms: usage.hf.p95_ms, note: "API, effort low" },
      { key: "of", label: "Opus 5.5 few-shot", ms: usage.of.p95_ms, note: "API, effort low" },
    ] as { key: RunKey; label: string; ms: number; note: string }[],
    inspectPresets: INSPECT.filter(([id]) => byId.has(id)).map(([id, label]) => ({ label, message: byId.get(id)! })),
    readers,
    internals: summary.baseline_internals as Internals,
    alternatives: summary.baseline_alternatives as Alternative[],
    sweep: summary.cascade_sweep as { llm: string; set: string; band: string; share_to_llm: number; macro_F1: number; phishing_recall: number; inr_per_month: number }[],
    casePaper: {
      table: summary.case.table_91_1 as Record<string, Record<Label, [number, number]>>,
      perMillion: summary.case.cost_per_million as Record<string, number>,
      p95: summary.case.latency_p95_ms as Record<string, number>,
      newRecall: summary.case.new_scam_recall as Record<string, number>,
      share: summary.case.cascade_share as number,
      phishingPerMonth: summary.case.costs.phishing_messages_per_month as number,
      saving: summary.case.costs.cascade_saving_vs_llm as number,
    },
  }
}

export type Internals = {
  n_train: number; label_counts: Record<Label, number>; vocabulary: number; unigrams: number; bigrams: number; nonzeros: number
  bytes_sparse: number; bytes_dense: number; n_iter: number; train_loss: number; multinomial: boolean; default_proba: Record<Label, number>
  vectorizer: { lowercase: boolean; token_pattern: string; ngram_range: number[]; min_df: number; sublinear_tf: boolean; smooth_idf: boolean; norm: string }
  logreg: { penalty: string; C: number; solver: string; max_iter: number; tol: number; class_weight: string | null; fit_intercept: boolean }
}
export type Alternative = {
  variant: string; old_macro_F1: number; old_phishing_P: number; old_phishing_R: number; new_caught: number; new_scams: number
  new_false_alarms: number; new_normal: number; new_below_band: number | null; cascade_caught: number | null
  cascade_share_to_llm: number | null; cascade_old_macro_F1: number | null
}

export type RunResult = {
  perClass: { label: Label; precision: number; recall: number; f1: number; support: number }[]
  macro: number
  confusion: number[][]
}
export type RetrainCell = { weight: number; error_rate: number; recall_mean: number; recall_std: number; f1_mean: number; f1_std: number }
export type RetrainGrid = { teacher: string; seeds: number; weights: number[]; error_rates: number[]; before: { recall_mean: number; recall_std: number; f1_mean: number }; cells: RetrainCell[] }

export function cellOf(g: RetrainGrid, weight: number, error: number) {
  return g.cells.find((c) => c.weight === weight && Math.abs(c.error_rate - error) < 1e-9)!
}

function pick<T extends object, K extends keyof T>(o: T, keys: K[]) {
  return Object.fromEntries(keys.map((k) => [k, o[k]])) as Pick<T, K>
}

let cache: ReturnType<typeof build> | null = null
export const getSite = () => (cache ??= build())
export type Site = ReturnType<typeof build>
export { LABELS }
