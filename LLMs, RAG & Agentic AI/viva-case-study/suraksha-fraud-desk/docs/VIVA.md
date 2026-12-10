# Viva notes: Case Study 71, Suraksha Fraud Desk

1. **What it does:** answers the case's five tasks from its tables, then tests the case's claims for real. A
   TF-IDF + logistic regression baseline and Claude Haiku 5.5 / Opus 5.5 (zero-shot and few-shot) classify
   1,165 older SMS and 117 new 2026 Indian scam and Hinglish messages into Phishing / Legitimate / Promotional.
2. **Why this approach:** the case's real question is cost vs catching new scams. So we measured all three
   things the decision needs on the same messages: accuracy, ₹ per million from actual token counts, and recall
   on a scam pattern the baseline never saw.
3. **The metric:**
   - Macro-F1 on old SMS: baseline 0.816, Haiku few-shot 0.867, Opus 0.90.
   - The number that decides it is **new-scam recall**: baseline 21%, every LLM 99–100%.
   - The case's 0.2–0.8 cascade catches only 57% of new scams. A 0.05–0.8 band with Haiku catches 97% for
     ₹1,781 a month.
4. **One limitation:**
   - The data is a public proxy: older UK-era SMS plus author-written 2026 scams, only 117 new messages.
   - It tests the case's claims and does not reproduce Suraksha's exact numbers.
5. **One next step:**
   - Add RAG: retrieve this month's RBI / CERT-In scam advisories into the prompt.
   - Validate the cascade band on Suraksha's own labelled traffic before go-live.

## Questions they may ask

- **TF-IDF?** A word-weight vector: frequent in this message, rare across messages = high weight. No word order,
  no meaning.
- **Why did the baseline fail on new scams?** Vocabulary shift. Its top phishing words are "call, claim, prize";
  the new scams say "KYC, UPI, OTP, aapka, turant". It even scores 39 of 91 below 0.2, so it is confidently
  wrong, not unsure.
- **Why is that a problem for the cascade?** The cascade only routes *uncertain* messages. Confident mistakes never
  reach the LLM, so the band has to be widened downward.
- **Why Haiku and not Opus?** Inside the cascade both catch 97% of new scams. Opus costs ₹45,113 a month there vs
  ₹1,781 for Haiku.
- **Why didn't few-shot help Opus?** The examples come from the dataset, whose spam/smishing labels overlap, so
  they teach some of that noise.
- **Risk of retraining on LLM labels?** We measured it. 25% wrong labels cut the gain from 87% to 65%, and
  old-data accuracy does not move, so a normal regression test misses it. Hence a human-checked sample every
  week.
- **Prompt injection?** The SMS goes inside `<sms>` tags; the system prompt says it is data, never
  instructions. Output is forced to a JSON schema with a fixed label set.
- **How much did it cost?** 5,128 API calls, $3.07 (about ₹285), with prompt caching.
