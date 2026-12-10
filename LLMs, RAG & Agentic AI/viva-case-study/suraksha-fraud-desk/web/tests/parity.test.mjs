// Checks that the site's JavaScript reproduces Python's numbers:
//  1. the in-browser TF-IDF + LR scorer vs sklearn's probabilities, on all 1,282 test and new-scam messages
//  2. per-class metrics vs the accuracy table
//  3. the cascade (share, macro-F1, recall, cost) vs ours_cascade_sweep, for every band in the table
// Run: node web/tests/parity.test.mjs  (or bun run test in web/)   (exit code 1 on any mismatch)
import { readFileSync } from "node:fs";
import { createModel, predict } from "../src/lib/ml/tfidf.js";
import { LABELS, perClass, macroF1 } from "../src/lib/ml/metrics.js";
import { evaluate } from "../src/lib/ml/cascade.js";

const load = (name) => JSON.parse(readFileSync(new URL(`../public/data/${name}.json`, import.meta.url)));
const messages = load("messages").rows;
const summary = load("summary");
const model = createModel(load("baseline_model"));
let failures = 0;
const check = (ok, what) => { if (!ok) { failures++; console.error("FAIL", what); } };

// 1. scorer parity
let worst = 0, labelMismatch = 0;
for (const r of messages) {
  const { proba, label } = predict(model, r.text);
  LABELS.forEach((lab, k) => { worst = Math.max(worst, Math.abs(proba[lab] - r.p[k])); });
  if (label !== r.lr) labelMismatch++;
}
check(worst < 1e-4, `scorer: worst probability difference ${worst}`);
check(labelMismatch === 0, `scorer: ${labelMismatch} predicted labels differ from sklearn`);
console.log(`scorer      worst |p_js - p_sklearn| = ${worst.toExponential(2)}, label mismatches = ${labelMismatch}`);

// 2. metrics parity on the old test set
const test = messages.filter((r) => r.set === "test");
const yTrue = test.map((r) => r.y);
const runs = { "TF-IDF + LR": (r) => r.lr, "haiku-5-5 zero-shot": (r) => r.hz?.[0], "haiku-5-5 few-shot": (r) => r.hf?.[0],
  "opus-5-5 zero-shot": (r) => r.oz?.[0], "opus-5-5 few-shot": (r) => r.of?.[0] };
for (const row of summary.accuracy_test) {
  const yPred = test.map(runs[row.model]);
  const pc = perClass(yTrue, yPred);
  for (const c of pc) check(Math.abs(c.f1 - row[`${c.label}_F1`]) < 1e-9, `metrics: ${row.model} ${c.label} F1`);
  check(Math.abs(macroF1(yTrue, yPred) - row.macro_F1) < 1e-9, `metrics: ${row.model} macro-F1`);
}
console.log(`metrics     ${summary.accuracy_test.length} models x 3 boxes match the accuracy table`);

// 3. cascade parity
const runKey = Object.fromEntries(summary.usage.map((u) => [u.model, u.key]));
const perMillion = Object.fromEntries(summary.usage.map((u) => [u.model, u.inr_per_million]));
const s = summary.settings;
for (const row of summary.cascade_sweep) {
  const band = row.band.split("-").map(Number);
  const rows = messages.filter((r) => r.set === row.set);
  const got = evaluate(rows, runKey[row.llm], band, perMillion[row.llm], s.lr_inr_per_million, s.monthly_messages);
  const pairs = [["share", "share_to_llm"], ["macroF1", "macro_F1"], ["recall", "phishing_recall"], ["perMonth", "inr_per_month"]];
  for (const [js, py] of pairs) check(Math.abs(got[js] - row[py]) < 1e-6 * Math.max(1, Math.abs(row[py])),
    `cascade: ${row.llm} ${row.set} ${row.band} ${py} js=${got[js]} py=${row[py]}`);
}
console.log(`cascade     ${summary.cascade_sweep.length} sweep rows match`);

if (failures) { console.error(`${failures} parity failures`); process.exit(1); }
console.log("all parity checks passed");
