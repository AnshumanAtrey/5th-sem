// The cascade from src/cascade/router.py: the baseline scores every message; a message whose phishing probability
// lies inside [lo, hi] (both ends included) takes the LLM's answer instead.
import { presentMacroF1, recallFor } from "./metrics.js";

export function route(rows, run, lo, hi) {
  return rows.map((r) => {
    const routed = r.p[0] >= lo && r.p[0] <= hi;
    return { row: r, routed, final: routed ? (r[run] ? r[run][0] : null) : r.lr };
  });
}

// cost per million = baseline on every message + the LLM on the routed share
export function evaluate(rows, run, [lo, hi], llmPerMillion, lrPerMillion, monthlyMessages) {
  const out = route(rows, run, lo, hi);
  const yTrue = out.map((o) => o.row.y);
  const yPred = out.map((o) => o.final);
  const share = out.filter((o) => o.routed).length / out.length;
  const perMillion = lrPerMillion + share * llmPerMillion;
  return {
    share,
    routed: out.filter((o) => o.routed).length,
    macroF1: presentMacroF1(yTrue, yPred),
    recall: recallFor(yTrue, yPred),
    caught: out.filter((o) => o.row.y === "phishing" && o.final === "phishing").length,
    phishing: yTrue.filter((y) => y === "phishing").length,
    perMillion,
    perMonth: (perMillion * monthlyMessages) / 1e6,
    outcomes: out,
  };
}
