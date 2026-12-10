# Case Study 71 – Suraksha Digital Payments Fraud Desk: answers from the case tables

Anshuman Atrey · 150096724029 · B.Tech CSE 2024–28 · LLMs, RAG & Agentic AI

All numbers below come from Tables 91.1 and 91.2 of the problem statement. They are computed in
`src/case_paper/answers.py` and checked in `tests/test_case_answers.py`. Our own measurements on real SMS
data are in the README and `results/tables/`.

## Task 91.1 – From classical NLP to LLMs

**(a) TF-IDF and logistic regression.** TF-IDF turns a message into a vector with one weight per word (or
word pair) in the vocabulary. Term frequency rewards words that occur in this message. Inverse document
frequency down-weights words that occur in most messages ("the", "your") and up-weights rare, telling words
("KYC", "credited", "% off"). The vector records which words appear and how distinctive they are. It does not
record word order, meaning or context.

Logistic regression learns one weight per word for each class. For a new message it adds up the weights of the
words present and passes the three sums through a softmax, which gives a probability per class. What it learns
is a list of words that push towards Phishing ("click", "verify", "link"), towards Legitimate alert ("debited",
"A/c", "avl bal") and towards Promotional ("offer", "sale", "subscribe"). That weight list is also its
explanation.

**(b) What an LLM adds.**
- *Contextual meaning:* a transformer reads the whole message with attention. "Your account is blocked, click
  to unblock" and "your account was debited" share words but mean different things, and the LLM sees the
  difference.
- *World knowledge:* from pre-training it knows that banks do not ask for OTPs by SMS, that "KYC pending" is a
  common Indian fraud lure, and what a look-alike domain is.
- *Zero-shot ability:* it can classify from a written definition of the classes with no labelled data, and adapt
  through a prompt change instead of retraining.

## Task 91.2 – Accuracy metrics

F1 = 2PR / (P + R). Macro-F1 = the unweighted mean of the three class F1 scores.

| Rank | Model | Phishing F1 | Legitimate F1 | Promotional F1 | Macro-F1 |
|---|---|---|---|---|---|
| 1 | LLM few-shot | 0.945 | 0.965 | 0.905 | **0.938** |
| 2 | TF-IDF + logistic regression | 0.920 | 0.970 | 0.915 | **0.935** |
| 3 | LLM zero-shot | 0.914 | 0.939 | 0.855 | **0.903** |

The few-shot LLM leads the one-day baseline by only 0.003 macro-F1. The baseline is better on Legitimate and
Promotional; the LLM wins only on Phishing, mainly through recall (0.96 vs 0.90). Zero-shot is clearly last:
without examples the LLM confuses Promotional with the other two classes.

## Task 91.3 – Cost of catching more phishing

**(a) Monthly cost for 2 million messages:** baseline = 2 × ₹150 = **₹300**. LLM few-shot = 2 × ₹46,000 =
**₹92,000**.

**(b) Extra phishing caught:** 20% of 2,000,000 = 400,000 phishing messages a month. Recall difference =
0.96 − 0.90 = 0.06, so the LLM catches **24,000 more** phishing messages a month.

**(c) Extra cost per additional catch:** (₹92,000 − ₹300) / 24,000 = **₹3.82** per additional phishing message
caught.

## Task 91.4 – Handling new scam patterns

**(a) Why the baseline fell to 0.55.** The baseline only knows the words it saw in its 40,000 training messages.
A new Hinglish "KYC pending, click link" scam uses words it has rarely or never seen ("aapka", "turant",
"band ho jayega") or that it learned from legitimate messages ("KYC", "account", "bank"). Unknown words get no
weight, and familiar bank words even push the message towards Legitimate. This is a vocabulary and
distribution shift. The LLM held up (0.89) because it understands the intent: an urgent threat plus a request
to click a link is a phishing pattern in any language mix, and it already knows Hinglish from pre-training.

**(b) Cascade cost.** The baseline scores every message (₹300 a month). The 12% of messages with phishing
probability between 0.2 and 0.8 go to the LLM: 0.12 × 2,000,000 = 240,000 messages × ₹46,000 per million =
₹11,040. **Total ₹11,340 a month, 87.7% less than the LLM alone.**

**(c) Weekly retraining on LLM labels.** Each week, the messages the LLM classified (especially the routed,
uncertain ones and any newly reported scams) are added to the baseline's training data with the LLM's labels,
and the baseline is retrained. New scam words then get weights, and the baseline catches the new pattern on its
own, so fewer messages need the expensive LLM. The risk is that the baseline learns the LLM's mistakes. Wrong
labels become training data, the retrained baseline repeats them with high confidence, and confident messages
are never routed back to the LLM, so the error never gets corrected. Controls: a human-checked sample of LLM
labels every week, only adding labels the LLM gave with high agreement (for example, zero-shot and few-shot
agree), and a fixed human-labelled test set that every new model must beat before it is deployed.

## Task 91.5 – Choosing a model

A classical model is the better choice when:
1. **Volume is high and the margin is thin**: millions of messages a month, where ₹150 against ₹46,000 per
   million decides the budget.
2. **Latency matters**: inline filtering before the SMS reaches the user needs milliseconds (4 ms vs 1.4 s p95).
3. **Plenty of labelled data exists and the patterns are stable**: 40,000 labels already give a 0.935 macro-F1.
4. **Data must stay in-house or decisions must be auditable**: the model runs on a CPU server with no third-party
   API, and its word weights are a fixed, inspectable explanation.

An LLM is clearly better when:
1. **Patterns change fast or labels are scarce**: new scams, new languages or code-mixed text such as Hinglish,
   where the baseline has no training data (recall 0.89 vs 0.55 on the new scam).
2. **The error is expensive and the volume is small enough**: the uncertain slice of traffic, or high-value
   cases where a missed phishing message costs far more than ₹3.82.
