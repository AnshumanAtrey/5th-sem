// The trained baseline (scikit-learn TfidfVectorizer + LogisticRegression), ported so the page can score any
// text exactly as the Python model does. web/tests/parity.test.mjs checks it against sklearn's probabilities.

// sklearn's token_pattern (?u)\b\w\w+\b = maximal runs of Unicode word characters, at least 2 long
const WORD_RUN = /[\p{L}\p{N}_]+/gu;

export function tokenize(text) {
  const tokens = [];
  for (const m of text.toLowerCase().matchAll(WORD_RUN)) {
    if ([...m[0]].length >= 2) tokens.push(m[0]);
  }
  return tokens;
}

export function createModel(json) {
  return { ...json, index: new Map(json.terms.map((t, i) => [t, i])) };
}

// word 1-grams and 2-grams that are in the vocabulary, with sublinear tf * idf, l2-normalised
export function vectorize(model, text) {
  const tokens = tokenize(text);
  const grams = tokens.slice();
  for (let i = 0; i + 1 < tokens.length; i++) grams.push(`${tokens[i]} ${tokens[i + 1]}`);
  const counts = new Map();
  for (const g of grams) {
    const j = model.index.get(g);
    if (j !== undefined) counts.set(j, (counts.get(j) || 0) + 1);
  }
  const feats = [];
  let sq = 0;
  for (const [j, c] of counts) {
    const v = (1 + Math.log(c)) * model.idf[j];
    feats.push({ j, term: model.terms[j], v });
    sq += v * v;
  }
  const norm = Math.sqrt(sq) || 1;
  for (const f of feats) f.v /= norm;
  return { tokens, feats };
}

export function predict(model, text) {
  const { tokens, feats } = vectorize(model, text);
  const logits = model.intercept.map((b, k) => feats.reduce((s, f) => s + f.v * model.coef[k][f.j], b));
  const top = Math.max(...logits);
  const exp = logits.map((z) => Math.exp(z - top));
  const total = exp.reduce((a, b) => a + b, 0);
  const proba = Object.fromEntries(model.classes.map((c, k) => [c, exp[k] / total]));
  const label = model.classes[exp.indexOf(Math.max(...exp))];

  // how much each n-gram pushes towards phishing, against the average of the other two boxes
  const ph = model.classes.indexOf("phishing");
  const others = model.classes.map((_, k) => k).filter((k) => k !== ph);
  for (const f of feats) {
    const rest = others.reduce((s, k) => s + model.coef[k][f.j], 0) / others.length;
    f.push = f.v * (model.coef[ph][f.j] - rest);
  }
  return { proba, label, tokens, feats, known: feats.length };
}
