// The same metrics as src/evaluation/metrics.py. A missing answer counts as a miss for the true box.

export const LABELS = ["phishing", "legitimate", "promotional"];

export function perClass(yTrue, yPred, labels = LABELS) {
  return labels.map((lab) => {
    let tp = 0, fp = 0, support = 0;
    for (let i = 0; i < yTrue.length; i++) {
      if (yTrue[i] === lab) support++;
      if (yPred[i] === lab) (yTrue[i] === lab ? tp++ : fp++);
    }
    const precision = tp + fp ? tp / (tp + fp) : 0;
    const recall = support ? tp / support : 0;
    const f1 = precision + recall ? (2 * precision * recall) / (precision + recall) : 0;
    return { label: lab, precision, recall, f1, support };
  });
}

export const mean = (xs) => xs.reduce((a, b) => a + b, 0) / xs.length;

export function macroF1(yTrue, yPred) {
  return mean(perClass(yTrue, yPred).map((c) => c.f1));
}

// macro-F1 over the boxes that occur in the truth (the new-scam set has no promotional messages)
export function presentMacroF1(yTrue, yPred) {
  return mean(perClass(yTrue, yPred).filter((c) => c.support > 0).map((c) => c.f1));
}

export function recallFor(yTrue, yPred, label = "phishing") {
  let n = 0, hit = 0;
  for (let i = 0; i < yTrue.length; i++) if (yTrue[i] === label) { n++; if (yPred[i] === label) hit++; }
  return n ? hit / n : NaN;
}

export function falseAlarmRate(yTrue, yPred, label = "phishing") {
  let n = 0, hit = 0;
  for (let i = 0; i < yTrue.length; i++) if (yTrue[i] !== label) { n++; if (yPred[i] === label) hit++; }
  return n ? hit / n : NaN;
}

export function confusion(yTrue, yPred, labels = LABELS) {
  return labels.map((t) => labels.map((p) => yTrue.filter((y, i) => y === t && yPred[i] === p).length));
}
