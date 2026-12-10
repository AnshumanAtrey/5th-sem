# Recommendation: how Suraksha should classify 2 million reported SMS a month

Anshuman Atrey · 150096724029 · B.Tech CSE 2024–28 · Case Study 71, LLMs, RAG & Agentic AI · 10 Dec 2026

## Decision

Run a **cascade**:
- The TF-IDF + logistic regression baseline scores every message.
- Every message with a phishing probability between **0.05 and 0.8** goes to **Claude Haiku 5.5, few-shot**.
- The LLM's labels are human-sampled every week and fed back into a weekly retrain of the baseline.

Do not run the large model on all traffic, and do not use the case's 0.2–0.8 band.

## Why, in measured numbers

We tested on 1,165 older SMS and on 117 new 2026 Indian scam and Hinglish messages (README, Results). These are
public proxy data, not Suraksha's.

| Option | Monthly bill (2 M SMS) | New 2026 scams caught | Old-SMS macro-F1 |
|---|---|---|---|
| Baseline alone | ₹300 | 21% | 0.816 |
| Case's cascade (0.2–0.8) + Haiku | ₹969 | 57% | 0.852 |
| **Recommended cascade (0.05–0.8) + Haiku** | **₹1,781** | **97%** | **0.884** |
| Haiku 5.5 alone, few-shot | ₹7,567 | 100% | 0.867 |
| Opus 5.5 alone, few-shot | ₹2,28,980 | 100% | 0.895 |

1. **The baseline alone is not safe.** It catches 21% of new scams, so most of a new campaign reaches customers
   unflagged.
2. **The case's band is the wrong shape.** The baseline is not *unsure* about new scams; it is *confidently wrong*
   (39 of 91 score below 0.2). An uncertainty band that starts at 0.2 never routes them. Lowering the edge to 0.05
   costs ₹812 a month more than the case's band and lifts the share of new scams caught from 57% to 97%.
3. **A small model is enough for the routed slice.** Haiku and Opus catch the same 97% inside the cascade. Opus
   costs 25× more there (₹45,113 a month) and wins only 0.003 macro-F1 on old data (0.887 vs 0.884).
4. **Latency is not a blocker** for a reported-SMS desk: Haiku's p95 is 1.7 s, and 80% of messages never leave
   the 0.2 ms baseline.

## Conditions that come with it

- **Audit the teacher.** Retraining on LLM labels lifts week-2 recall from 19% to 87% (new messages weighted
  10×). With 25% of those labels wrong it reaches only 65%, and old-data accuracy hides the damage. A
  human-checked sample of each week's new labels is required before retraining.
- **Watch the routed share.** While a new campaign is live, up to 80% of its messages get routed, so the bill
  rises. A rising routed share is itself the alarm that a new pattern has arrived.
- **Treat SMS text as data.** The prompt fences each message in `<sms>` tags and tells the model never to follow
  instructions inside it, because a scam text can carry a prompt-injection payload aimed at the classifier.
- **Re-validate on Suraksha's own labelled traffic** before go-live. Our data is a public proxy: older UK-era
  SMS and author-written 2026 scams.

## When this would change

- If volume grew 50×, or the cascade's routed share stayed high for weeks, move from the API to a fine-tuned
  small open model hosted in-house.
- If regulators require every decision to be explainable word by word, keep the baseline as the decision of
  record and use the LLM's one-line reason only as an analyst aid.
