# Viva script: Case 71, Suraksha Fraud Desk

how to use: open http://localhost:3000 → read each question heading out loud → say its **closed** lines → open a
panel (▸) only to show proof or when they ask → say its lines → close it → next.
short forms: the full form is in brackets the first time a short form shows up in each section.

## Top of the page

**hero**
we built an SMS (short message service, a text message) fraud filter → every SMS goes into 1 of 3 boxes: phishing (a scam after your money or details), legitimate (normal) or promotional (ads).
we ran the case's cheap word-scoring model, TF-IDF (term frequency – inverse document frequency) + logistic regression, and Claude (Anthropic's LLM, large language model: Haiku 5.5 = small and cheap, Opus 5.5 = biggest and costliest) on the same 1,282 SMS → 1,165 older ones + 117 new 2026-style Indian ones.
the cheap model alone catches 21% of the new scams → our cascade (cheap model first, Claude only for the SMS it's unsure about) catches 97% for ₹1,781 a month.

**the demo window in the hero**
it replays recorded answers → each SMS gets the old model's phishing chance (0 to 1) → inside the band, Claude decides → outside it, the old model's answer stands → the case's band (0.20–0.80) and ours (0.05–0.80) side by side.

**number strip**
4 numbers = the whole story → old model 21% of 2026 scams, our weakest Claude run 99%, our cascade 97%, at ₹1,781 a month vs ₹92,000 if the case's LLM (large language model) read every SMS.
bottom row → 5,128 recorded API (application programming interface: how our code sends an SMS to Claude and gets the answer back) calls, 0 failed, $3.07 (US dollars) in total.

**where the data comes from** (the footer's "Data" column)
3 datasets, used as 2 groups →
1. Mendeley SMS Phishing Dataset (2022, real but older SMS, UK = United Kingdom era) → 5,825 SMS → 4,660 to train + 1,165 to test = the "old SMS".
2. ScamShield-IN (June 2026) → 62 Indian scams: KYC (know your customer), OTP (one-time password), UPI (Unified Payments Interface), loan, job, fake police and more.
3. Hinglish (Hindi + English mixed) scam set (August 2026) → 29 Hinglish scams + 26 normal Hinglish chats.

2 + 3 together = the "2026 SMS": 91 scams + 26 normal chats = 117 → written by those datasets' authors, not taken from real inboxes → so our numbers test the case's claims, they don't copy Suraksha's exact figures.

## 91.1 From classical NLP (natural language processing) to LLMs (large language models)

### 91.1 (a) what TF-IDF represents, what logistic regression learns

**closed**
we take an SMS → cut it into words and word pairs → give each known one a number: high if it's in this SMS and rare in other SMS → that list of numbers = TF-IDF (term frequency – inverse document frequency).
logistic regression learned one weight per word for each box → multiply, add up → turn the 3 totals into chances that add to 100% → biggest chance wins.
those weights are the whole model, and also the explanation of every answer.

**▸ inside the baseline: one SMS, step by step** (pick "UPI (Unified Payments Interface) request scam, Hinglish")
one 2026 scam from our data, going through the model with its actual numbers →
1. lowercase it → cut it into words (tokens: runs of 2+ letters or digits) → 17 words.
2. join each word with the next → 16 pairs (bigrams = 2-word phrases), so short phrases count too → 33 pieces.
3. look each piece up in the dictionary it built in training (12,147 entries, sorted A to Z; the column number = the piece's seat number) → only 8 are known → 23 are new ("upi", "approve", "karein") → thrown away, invisible to it.
4. for each known piece → TF (term frequency) = 1 + ln(count) (ln = natural log), how often it's in this SMS → IDF (inverse document frequency) = ln((1 + n) ÷ (1 + df)) + 1 (n = 4,660 training SMS, df = document frequency = how many of them contain the piece) → rarer = bigger number.
5. multiply the two → divide by the length of the whole list (√ of the sum of squares) → so a long SMS doesn't score higher just for being long.
6. the SMS is now a row of 12,147 numbers, all zero except 8 → stored as CSR (compressed sparse row): data = the 8 values (float64 = decimal numbers, 64 bits each), indices = their column numbers (int32 = whole numbers, 32 bits each), indptr (index pointer) = where this SMS starts and ends → 1.1 MB (megabytes) for all training SMS instead of 453 MB.
7. each piece has a learned weight per box → score z = starting score (intercept) + Σ (sum of) value × weight → the words lean a bit to phishing, but the starting score leans to legitimate much harder → phishing −0.65, legitimate +1.55.
8. turn the 3 scores into chances (softmax: e^z ÷ the sum of all three e^z, e ≈ 2.718) → phishing 0.093, legitimate 0.835 → it says legitimate → wrong, it's a scam.
9. the case's rule sends only 0.2–0.8 to Claude → 0.093 is outside → scam missed. our band starts at 0.05 → Claude reads it → phishing → caught.

last part: if this SMS were in training → loss = −ln(chance of the true box) = how wrong it was (2.4 here, big) → gradient = (chance − 1 for the true box, or − 0 for the others) × value = which way each weight moves → phishing weights go up, legitimate weights go down.

**▸ how training found the weights**
training = a loop → score all 4,660 training SMS → measure how wrong each answer was (loss) → find which weights caused it (gradient) → nudge them a little → repeat.
36,441 weights (12,147 pieces × 3 boxes) → it stopped after 30 rounds, when the error stopped falling (final loss 0.138).

**▸ which TF-IDF and which logistic regression we use**
TF-IDF → lowercase, single words + word pairs (n-grams 1–2, an n-gram = a run of n words), min_df = 2 (minimum document frequency: a piece must be in at least 2 training SMS), sublinear TF (1 + ln(count)), L2 norm (divide by the length).
logistic regression → L2 penalty (keeps the weights small so it doesn't just memorise), C = 1 (how strong that is: smaller C = smaller weights), lbfgs solver (limited-memory Broyden–Fletcher–Goldfarb–Shanno, the method that finds the weights step by step), multinomial (one softmax over all 3 boxes), no class weights (every box counts the same, though only 434 of 4,660 are phishing).

**▸ what it learned**
left = the words it trusts most for phishing → call, claim, prize, urgent, won.
right = the words 2026 scams actually use → rs (rupees), pay, kyc, karein, liye → "karein" and "liye" it has never seen, "kyc" (know your customer) counts for little.

### 91.1 (b) what an LLM (large language model) adds

**closed**
meaning → it reads the whole sentence in order → "account blocked, click to unblock" and "account debited" share words but mean different things.
world knowledge → it already knows banks never ask for an OTP (one-time password) by SMS, and what a KYC (know your customer) or UPI (Unified Payments Interface) scam looks like → none of that is in our training data.
zero-shot (no examples) → we only describe the 3 boxes and it sorts SMS in English, Hindi or Hinglish (Hindi + English mixed) → few-shot (a few examples) = same + 12 example SMS in the prompt → the model itself never changes.

**▸ one SMS, two readers**
the old model sees only the words it knows (crossed out = invisible to it) → it says legitimate for all 3, though 2 are scams.
Claude reads all of it → gets all 3 right → and gives the reason in plain English.

**▸ recall on 2026 messages**
recall = of the real scams, how many it caught → 91 scams from 2026 that no model trained on + 26 normal Hinglish chats → old model catches 21% of the scams → every Claude run 99–100%.

**▸ the exact prompt**
zero-shot = only the definitions of the 3 boxes → few-shot = same + 12 labelled SMS, 4 per box.
the answer is forced into JSON (JavaScript Object Notation, a fixed answer format) with only the 3 boxes, and each SMS sits inside <sms> tags so Claude treats it as data, never as instructions.
5,128 calls, 0 failed, $3.07 (US dollars) in total, about ₹285 → the fixed part of the prompt is cached (stored and re-read at a much lower price).

## 91.2 Accuracy metrics

**section line**
precision = of what it flagged, how much was really phishing → recall = of all the real phishing, how much it caught → F1 (F-score) = one number that's high only if both are.

### 91.2 (a) F1 for every class and model

**closed**
we take the case's P (precision) and R (recall) for each box and each model → put them in F1 = 2 × P × R ÷ (P + R) (the harmonic mean; the "1" means precision and recall weigh the same) → get 9 F1 scores.
example: baseline, phishing → 2 × 0.94 × 0.90 ÷ 1.84 = 0.920 → the table under it has all 9.

**▸ what precision, recall and F1 mean**
every answer lands in 1 of 4 boxes → TP (true positive) = caught, FN (false negative) = missed, FP (false positive) = false alarm, TN (true negative) = rightly ignored.
precision = TP ÷ (TP + FP) → recall = TP ÷ (TP + FN) → each box is scored the same way, as "the" class against the other two.

**▸ measured on 1,165 old SMS**
we measured it ourselves → switch zero-shot / few-shot and F1 / precision / recall → on old SMS all models are fairly close.

**▸ where each model goes wrong** (confusion matrix)
rows = the real box, columns = what the model said (Phish. = phishing, Legit. = legitimate, Promo. = promotional) → the diagonal is right, the rest are mistakes → e.g. the baseline calls 15 real phishing SMS legitimate.
click any cell → it opens those exact SMS in the explorer.

### 91.2 (b) macro-F1 and ranking

**closed**
macro-F1 = the plain average of the 3 F1s (every box counts equally, however many SMS it has) → few-shot 0.938 > baseline 0.935 > zero-shot 0.903.
few-shot wins by a hair, and only because it catches more phishing → the baseline is actually better on legitimate and promotional.

**▸ our own measured ranking**
on old SMS all 5 models are within 0.09 of each other (0.816 to 0.902) → on 2026 scams it's 21% vs 99–100% → that's the real difference.

## 91.3 Cost of catching more phishing

**section line**
2 million SMS (text messages) a month → first with the case's prices, then with what we actually paid.

### 91.3 (a) monthly cost for 2 million SMS

**closed**
cost = millions of SMS × price per million → baseline 2 × ₹150 = ₹300 a month → LLM (large language model) few-shot 2 × ₹46,000 = ₹92,000 a month.
with our real bills → Claude Haiku few-shot ₹7,567 a month, Opus few-shot ₹2,28,980 → which LLM you pick changes the bill 30×.

**▸ measured bills**
from the real token count of every call (tokens = the word pieces an LLM reads and writes; it's billed per million tokens) → ₹ per million SMS, ₹ per month (2 M = 2 million SMS), p95 latency (95th percentile: 95 of 100 answers come back faster than this), 2026 scams caught.
prices = Anthropic's list prices at ₹92.64 per US dollar → the baseline uses the case's ₹150 per million.

**▸ every option as a monthly plan**
old model alone ₹300 (21%) → the case's cascade ₹969 (57%) → our cascade ₹1,781 (97%) → Claude on everything ₹7,567 (100%).
each "Simulate in the lab" button loads that plan into the lab.

### 91.3 (b) how many more phishing SMS the LLM catches

**closed**
20% of 2 million = 4 lakh phishing SMS a month → baseline catches 90% = 3.6 lakh → LLM (large language model) catches 96% = 3.84 lakh → the LLM catches 24,000 more every month.

**▸ the gap on 2026 scams**
that's with the case's numbers → on 2026 scams the gap is way bigger: 21% vs 99%+.

### 91.3 (c) extra cost per extra phishing SMS caught

**closed**
extra cost ÷ extra scams caught → (₹92,000 − ₹300) ÷ 24,000 = ₹3.82 per extra scam caught.
cheap next to one fraud → but we don't have to pay the LLM (large language model) for every SMS → that's the cascade in 91.4 (b).

**▸ bill against recall**
each dot = one option → monthly bill on a log scale (each step = 10× more) against scams caught → drag the budget slider → it shows the best option under that budget.

## 91.4 Handling new scam patterns

**section line**
the case says the baseline fell to 0.55 recall on a new scam → on the 2026 scams we tested, ours fell to 0.21.

### 91.4 (a) why the baseline fell, why the LLM held up

**closed**
new scams use new words → the old model can only score words it saw in training → a new word counts as zero.
a third of the words in 2026 scams are new to it (33% vs 12% in old scams) → with almost nothing it knows, it falls back to its starting score = 92% legitimate (because 3,863 of its 4,660 training SMS were legitimate) → so it's not unsure, it's confidently wrong: 39 of 91 scams score below 0.2.
the LLM (large language model) doesn't need a word list → it reads the intent: hurry + link + asks for money or an OTP (one-time password) = scam, in any language → every Claude run caught 99%+.

**▸ where the baseline scores each scam**
each bar = a bucket of phishing chance (0.0 = from 0 to 0.1, 0.1 = from 0.1 to 0.2 …) → % = how much of that group falls in the bucket → old scams sit near 1 → 2026 scams pile up near 0.

**▸ a third of their words are new**
share of words the old model has never seen (not in its dictionary) → 33% in 2026 scams vs 12% in old ones.

**▸ score any SMS yourself**
type any SMS → see which words push it towards phishing and which push it away ("not in the vocabulary: no weight" = it can't see that word at all) → the examples also show what Claude answered.

### 91.4 (b) the cascade and its monthly cost

**closed**
case's formula → baseline on every SMS ₹150 per million + 12% of SMS to the LLM (large language model) × ₹46,000 (= ₹5,520) → ₹5,670 per million → × 2 = ₹11,340 a month, 88% less than the LLM on everything.
but when we ran it, the 0.2–0.8 band (old SMS: 103 of 1,165 = 8.8% → 74 phishing, 23 promo offers, 6 chats) never gets the scams scored below 0.2 → 39 of the 91 never reach Claude → only 57% of 2026 scams caught.
start the band at 0.05 instead (the SMS it's unsure about → old SMS: 228 of 1,165 = 19.6% → 80 phishing, 83 promo offers, 65 chats; 2026: 94 of 117 → nearly all the new KYC, OTP, investment, UPI, fake-police, loan, insurance and job scams + 11 normal chats) → ₹1,781 a month → 97% caught.

**▸ cascade lab**
drag the band → every SMS we tested is replayed → below the band = the old model's answer stands, above = it's blocked as phishing, inside = Claude decides → catches, false alarms, macro-F1 (average F1 of the 3 boxes), traffic to Claude and the monthly bill update live.

**▸ band sweep**
4 bands with Claude Haiku few-shot inside → lower edge 0.2 → 57%, 0.1 → 85%, 0.05 → 97% for ₹1,781.
0.02 catches 100% but sends half of all SMS to Claude (₹4,249) → 0.05 is the sweet spot.

### 91.4 (c) weekly retrain on the LLM's labels, and the risk

**closed**
every week → take the SMS Claude labelled → add them to the training data (new ones count 10×) → retrain the old model → it learns the new words → fewer SMS need Claude.
risk → if Claude labels something wrong, the old model learns the mistake and repeats it confidently → confident SMS never go back to Claude → nobody fixes it.
measured → next week's scams caught go 19% → 87% with clean labels, but only 65% if a quarter of Claude's phishing labels are wrong, while old-SMS macro-F1 (average F1 of the 3 boxes) stays at 0.807–0.815, so a normal test won't notice → fix: a person checks a sample every week.

**▸ how the weekly retrain works**
week 1 → Claude labels the SMS it's sent, with a reason → weekend → old SMS + new SMS with Claude's labels (each new one counts 10× in the loss) → rebuild TF-IDF (term frequency – inverse document frequency) so new words like "upi" and "karein" get columns → re-fit the weights → week 2 → the retrained model scores next week's SMS on its own.

**▸ retrain lab**
pick how many of Claude's labels are wrong and how much weight new SMS get → see next week's catch rate and old-SMS macro-F1 change.

## 91.5 Choosing a model

**closed**
old-school model is better when →
1. volume is huge and money per SMS is tiny → ₹300 vs ₹92,000 a month.
2. speed matters → 0.23 ms (milliseconds) vs 1.7 s (seconds) at p95 (95 of 100 answers are faster than this) → fast enough to filter before the SMS reaches you.
3. lots of labelled data and the patterns don't change → on old SMS it's close to the LLMs (0.816 macro-F1).
4. data must stay in-house, or every decision must be explained word by word (its weights).

LLM (large language model) is clearly better when →
1. scams change faster than we can label them → 21% vs 99%+.
2. the slice is small and a miss is costly → only the unsure ~20% of SMS (phishing chance 0.05–0.80) → ₹1,781 a month → 97% caught.

**▸ could a better classical model change the choice?**
we tried 11 versions → one-vs-rest (3 separate yes/no models instead of one softmax), C picked by CV (cross-validation: split the training data in 5, train on 4, test on the 5th, rotate), L1 penalty (pushes many weights to exactly zero), balanced class weights (rare boxes count more), character 2–5 grams (runs of 2 to 5 letters), link / number / money flags, complement naive Bayes (a word-count probability model), linear SVM (support vector machine: draws the widest gap between the boxes).
the best ones catch 49 to 70 of the 91 new scams instead of 19 (the 70 one also flags 7 normal chats) → still far from Claude's 99%+ → so the choice stays.

## Recommendation

our answer → the old model scores every SMS → anything with a phishing chance between 0.05 and 0.80 (the ones it's unsure about: about 1 in 5 old SMS → promo offers, phishing that isn't the classic prize style, chats with money words, plus nearly all the new 2026 scams) goes to Claude Haiku 5.5 few-shot → ₹1,781 a month → 97% of new scams caught.
below 0.05 (it's sure it's safe: almost all everyday chats) → its answer stands → above 0.80 (it's sure it's phishing: classic prize and lottery texts) → blocked without asking Claude.
4 rules with it → a person checks a sample of Claude's labels every week, watch how many SMS go to Claude (a jump = a new scam wave), treat the SMS text as data never as instructions (prompt injection), re-test on Suraksha's own SMS before going live.
what would change it → 50× more volume → train our own small model in-house; regulators want word-by-word reasons → the old model stays the official decision; Opus inside the band catches the same 97% for about 25× the bill (₹45,113 vs ₹1,781).

**if they ask "what kind of SMS are in each range?"**
- below 0.05 (sure it's safe) → old: 909 SMS, 901 of them everyday chats like "have a good evening" → 2026: 15 normal chats + the 3 scams we still miss: a fake electricity-bill payment link, a "sent ₹5,000 to your UPI by mistake, please refund" scam, a Hinglish fake-police parcel scam.
- 0.05 to 0.80 (unsure → goes to Claude) → old: 228 SMS = 80 phishing (e.g. "log on to verify your login"), 83 promo offers (e.g. "txt PIC to 89080"), 65 chats → 2026: 83 of the 91 scams + 11 normal chats.
- above 0.80 (sure it's phishing) → classic prize texts like "Dear V0DAF0NE Customer, You are a 5,00,000 winner of Guaranteed Caller Prize" → all 28 old ones really were phishing, plus 5 lottery scams from 2026.

## Explorer

every SMS, every model's answer and its reason → filter by set (old or 2026), true box and model → any number on the page can be traced back to the exact messages.

## Footer

Data → the 3 datasets above, used as 2 groups (old SMS, 2026 SMS).
Papers → what we checked our idea against: LLM cascades (cheap model first, bigger model only when needed), FrugalGPT (the original cost-saving LLM cascade), an SMS phishing review, spam filters still missing new SMS campaigns, SpaLLM-Guard (LLMs vs classical models on SMS spam).
project folder → `python3.12 run_all.py --skip-llm` re-runs everything from the saved Claude answers, without calling the API (application programming interface) or paying again.
