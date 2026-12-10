import Link from "next/link"
import {
  ArrowRightIcon, ArrowsClockwiseIcon, ChartBarHorizontalIcon, ChartBarIcon, ChartScatterIcon, ChatsCircleIcon, FlaskIcon, FunctionIcon,
  GraduationCapIcon, GridFourIcon, KeyboardIcon, ListBulletsIcon, MagnifyingGlassIcon, RankingIcon, ReceiptIcon, ScalesIcon,
  SlidersHorizontalIcon, TableIcon, TagIcon, TerminalWindowIcon, TranslateIcon,
} from "@phosphor-icons/react/ssr"
import { Button } from "@/components/ui/button"
import { Hero } from "@/components/landing/hero"
import { Stats } from "@/components/landing/stats"
import { Recommendation } from "@/components/landing/recommendation"
import { Scorer } from "@/components/landing/scorer"
import { CascadeLab } from "@/components/landing/cascade-lab"
import { RetrainLab } from "@/components/landing/retrain-lab"
import { CostChart } from "@/components/landing/cost-chart"
import { Plans } from "@/components/landing/pricing"
import { Confusion, NewRecall, OldScores } from "@/components/landing/results"
import { ScoreDistPanel, UnknownWordsPanel, WordListsPanel } from "@/components/landing/problem"
import { Question, TaskSection } from "@/components/tasks/task"
import { Evidence, EvidenceGroup } from "@/components/tasks/evidence"
import { Inspector } from "@/components/tasks/inspector"
import {
  Alternatives, BillsTable, Bullets, CaseF1, Formula, MeasuredRanking, MetricsPrimer, PromptBox, RetrainFlow, SettingsTable,
  SweepTable, TrainingLoop, TwoReaders,
} from "@/components/tasks/explainers"
import { getSite } from "@/lib/data"
import { f3, inr, int, ms, pct } from "@/lib/format"

export default function Home() {
  const site = getSite()
  const { facts: f, caseCosts: cc, casePaper: cp, internals: i, results, usage, settings } = site
  const LR = "TF-IDF + logistic regression"
  const LLM = "LLM few-shot"
  const millions = settings.monthly_messages / 1e6
  const rLr = cp.table[LR].phishing[1]
  const rLlm = cp.table[LLM].phishing[1]
  const counts = { test: f.testCount, new_scam: f.freshCount }

  return (
    <>
      <Hero site={site} />
      <Stats site={site} />

      <TaskSection id="task-91-1" num="91.1" title="From classical NLP (natural language processing) to LLMs (large language models)"
        intro="What each machine actually computes when an SMS (short message service text) arrives: word arithmetic on one side, reading on the other.">
        <Question id="q-91-1a" tag="91.1 (a)" question="Explain what TF-IDF features represent and what a logistic regression classifier learns from them."
          answer={<>
            <p><strong>TF-IDF</strong> (term frequency–inverse document frequency) turns an SMS (short message service text) into one number per dictionary entry: the {int(i.vocabulary)} words and word pairs that appear in at least 2 training SMS.
              The number is high when the piece is frequent in this SMS (TF, term frequency) and rare across the {int(i.n_train)} training SMS (IDF, inverse document frequency). It records which pieces appear, not their
              order or meaning, and a piece outside the dictionary counts as nothing.</p>
            <p><strong>Logistic regression</strong> learns one weight per piece for each of the three boxes, plus a starting score. It adds up weight × value for the pieces in the
              SMS and turns the three totals into probabilities with softmax. The weights are the whole model, and also its explanation.</p>
          </>}>
          <EvidenceGroup>
            <Evidence id="inside" icon={<MagnifyingGlassIcon />} title="Inside the baseline: one SMS, step by step"
              hint="Tokens, dictionary, TF (term frequency) and IDF (inverse document frequency), the matrix, the scores, softmax and the cascade, with real numbers">
              <Inspector presets={site.inspectPresets} internals={i} caseBand={settings.case_band} />
            </Evidence>
            <Evidence id="training" icon={<GraduationCapIcon />} title="How training found the weights" hint="Loss, gradient and the rounds of L-BFGS">
              <TrainingLoop site={site} />
            </Evidence>
            <Evidence id="settings" icon={<SlidersHorizontalIcon />} title="Which TF-IDF and which logistic regression we use"
              hint="Every setting read off the saved model, the options we did not take, and how each part is stored">
              <SettingsTable site={site} />
            </Evidence>
            <Evidence id="learned" icon={<ListBulletsIcon />} title="What it learned" hint="Its strongest phishing words, against the words 2026 scams actually use">
              <WordListsPanel site={site} />
            </Evidence>
          </EvidenceGroup>
        </Question>

        <Question id="q-91-1b" tag="91.1 (b)" question="Explain what an LLM adds: contextual meaning, world knowledge and zero-shot ability."
          answer={<>
            <p><strong>Contextual meaning.</strong> An LLM (large language model) reads the whole message with attention, so order and intent count: &ldquo;your account is blocked, click to unblock&rdquo;
              and &ldquo;your account was debited&rdquo; share words but mean different things.</p>
            <p><strong>World knowledge.</strong> It knows banks never ask for an OTP (one-time password) by SMS (short message service), what a UPI (Unified Payments Interface) collect request is, and that &ldquo;KYC (know your customer) pending&rdquo; is a common Indian
              fraud lure, though none of that is in our training data.</p>
            <p><strong>Zero-shot ability.</strong> It sorts messages from a written definition of the three boxes alone, in English, Hindi or Hinglish, and adapts through a prompt
              change instead of a retrain. Few-shot adds labelled examples to the same prompt; the model itself never changes.</p>
          </>}>
          <EvidenceGroup>
            <Evidence id="readers" icon={<ChatsCircleIcon />} title="One SMS, two readers" hint="What the baseline can see next to what Claude answered, on 2026 messages">
              <TwoReaders site={site} />
            </Evidence>
            <Evidence id="recall-2026" icon={<ChartBarHorizontalIcon />} title="Recall on 2026 messages, every model" hint="Scams no model was trained on, plus normal Hinglish chats">
              <NewRecall results={results} normalCount={f.normalCount} />
            </Evidence>
            <Evidence id="prompt" icon={<TerminalWindowIcon />} title="The exact prompt" hint="Zero-shot definitions, what few-shot adds, and what the run cost">
              <PromptBox site={site} />
            </Evidence>
          </EvidenceGroup>
        </Question>
      </TaskSection>

      <TaskSection id="task-91-2" num="91.2" title="Accuracy metrics" tint
        intro="Precision: of the messages flagged, how many were right. Recall: of the real ones, how many were caught. F1 (F-score): the balance of the two.">
        <Question id="q-91-2a" tag="91.2 (a)" question="Compute the F1 score for every class and model."
          answer={<>
            <p>F1 (F-score) is the harmonic mean of precision (P) and recall (R), so it is high only when both are. The case gives P and R on its SMS (short message service) test set for the TF-IDF (term frequency–inverse document frequency) + logistic regression baseline and for an LLM (large language model), zero-shot and few-shot.</p>
            <Formula>F1 = 2 × P × R ÷ (P + R)<br />Baseline, phishing: 2 × {cp.table[LR].phishing[0].toFixed(2)} × {rLr.toFixed(2)} ÷ ({cp.table[LR].phishing[0].toFixed(2)} + {rLr.toFixed(2)}) = {f3(2 * cp.table[LR].phishing[0] * rLr / (cp.table[LR].phishing[0] + rLr))}</Formula>
          </>}
          extra={<CaseF1 site={site} />}>
          <EvidenceGroup>
            <Evidence id="metrics" icon={<FunctionIcon />} title="What precision, recall and F1 mean" hint="From the four cells of a confusion matrix">
              <MetricsPrimer />
            </Evidence>
            <Evidence id="measured" icon={<ChartBarIcon />} title={`Measured on ${int(f.testCount)} real old SMS`} hint="Precision, recall and F1 per box, baseline against Claude zero-shot and few-shot">
              <OldScores results={results} testCount={f.testCount} />
            </Evidence>
            <Evidence id="confusion" icon={<GridFourIcon />} title="Where each model goes wrong" hint="Confusion matrices; every cell opens those messages in the explorer">
              <Confusion results={results} counts={counts} />
            </Evidence>
          </EvidenceGroup>
        </Question>

        <Question id="q-91-2b" tag="91.2 (b)" question="Compute the macro-F1 of each model and rank the models."
          answer={<>
            <Formula>macro-F1 (macro-averaged F1) = (F1 phishing + F1 legitimate + F1 promotional) ÷ 3</Formula>
            <ol className="grid gap-1.5">
              {[...site.caseF1].sort((a, b) => a.rank - b.rank).map((r) => (
                <li key={r.model} className="flex items-baseline justify-between gap-4 border-b border-dashed pb-1.5 last:border-0">
                  <span><span className="mr-2 font-mono text-xs">{r.rank}.</span><span className="text-foreground">{r.model}</span></span>
                  <strong className="font-semibold tabular">{f3(r.macro_F1)}</strong>
                </li>
              ))}
            </ol>
            <p>The few-shot LLM (large language model) wins by a hair, and only through phishing recall. The TF-IDF (term frequency–inverse document frequency) baseline is better on legitimate and promotional messages.</p>
          </>}>
          <EvidenceGroup>
            <Evidence id="ranking" icon={<RankingIcon />} title="Our own measured ranking" hint="Five classifiers, old SMS (short message service texts) and the scams of 2026">
              <MeasuredRanking site={site} />
            </Evidence>
          </EvidenceGroup>
        </Question>
      </TaskSection>

      <TaskSection id="task-91-3" num="91.3" title="Cost of catching more phishing"
        intro={`${int(settings.monthly_messages)} reported SMS (short message service texts) a month, first on the case's prices, then on the tokens we actually paid for.`}>
        <Question id="q-91-3a" tag="91.3 (a)" question="Compute the monthly cost of each model for 2 million messages."
          answer={<>
            <p>The baseline is TF-IDF (term frequency–inverse document frequency) + logistic regression; the case prices it and the LLM (large language model) per million SMS (short message service texts).</p>
            <Formula>Baseline: {millions} × ₹{int(cp.perMillion[LR])} = <strong>{inr(cc.monthly_cost_lr_inr)}</strong> a month<br />
              LLM few-shot: {millions} × ₹{int(cp.perMillion[LLM])} = <strong>{inr(cc.monthly_cost_llm_inr)}</strong> a month</Formula>
            <p>From real token bills: Claude Haiku 5.5 few-shot costs {inr(usage.hf.inr_per_month)} a month and Opus 5.5 few-shot {inr(usage.of.inr_per_month)}. The model choice moves the bill
              {" "}{Math.round(usage.of.inr_per_month / usage.hf.inr_per_month)}×.</p>
          </>}>
          <EvidenceGroup>
            <Evidence id="bills" icon={<ReceiptIcon />} title="Measured bills from real token counts" hint="₹ per million, ₹ per month, latency and 2026 recall per model">
              <BillsTable site={site} />
            </Evidence>
            <Evidence id="plans" icon={<TagIcon />} title="Every option as a monthly plan" hint="Baseline, the case's cascade, ours and Claude on everything; each loads into the lab">
              <Plans site={site} />
            </Evidence>
          </EvidenceGroup>
        </Question>

        <Question id="q-91-3b" tag="91.3 (b)" question="If 20% of messages are phishing, how many more phishing messages per month does the few-shot LLM catch than the baseline?"
          answer={<>
            <Formula>phishing per month = {pct(settings.monthly_messages ? cp.phishingPerMonth / settings.monthly_messages : 0)} × {int(settings.monthly_messages)} = {int(cp.phishingPerMonth)}<br />
              baseline catches {rLr.toFixed(2)} × {int(cp.phishingPerMonth)} = {int(rLr * cp.phishingPerMonth)}<br />
              LLM catches {rLlm.toFixed(2)} × {int(cp.phishingPerMonth)} = {int(rLlm * cp.phishingPerMonth)}</Formula>
            <p>The few-shot LLM (large language model) catches <strong>{int(cc.extra_phishing_caught_per_month)} more</strong> phishing messages a month than the TF-IDF (term frequency–inverse document frequency) baseline.</p>
          </>}>
          <EvidenceGroup>
            <Evidence id="recall-gap" icon={<ChartBarHorizontalIcon />} title="On 2026 scams the gap is far bigger" hint="Measured recall on scams no model trained on">
              <NewRecall results={results} normalCount={f.normalCount} />
            </Evidence>
          </EvidenceGroup>
        </Question>

        <Question id="q-91-3c" tag="91.3 (c)" question="Compute the extra cost per additional phishing message caught."
          answer={<>
            <Formula>({inr(cc.monthly_cost_llm_inr)} − {inr(cc.monthly_cost_lr_inr)}) ÷ {int(cc.extra_phishing_caught_per_month)} = <strong>₹{cc.extra_cost_per_extra_catch_inr.toFixed(2)}</strong> per extra phishing message caught</Formula>
            <p>Cheap next to one successful fraud. So the real question is how to buy those catches without paying the LLM (large language model) for every message: the cascade in 91.4 (b).</p>
          </>}>
          <EvidenceGroup>
            <Evidence id="cost-chart" icon={<ChartScatterIcon />} title="Bill against recall, every option" hint="Log-scale bill, with a budget slider and the best buy under it">
              <CostChart points={site.points} />
            </Evidence>
          </EvidenceGroup>
        </Question>
      </TaskSection>

      <TaskSection id="task-91-4" num="91.4" title="Handling new scam patterns" tint
        intro={`The case's baseline fell to ${cp.newRecall[LR].toFixed(2)} on a new Hinglish scam. On the 2026 scams we tested, ours falls to ${f3(f.lrNewRecall)}.`}>
        <Question id="q-91-4a" tag="91.4 (a)" question="Explain why the baseline's recall fell to 0.55 on the new scam and why the LLM held up better."
          answer={<>
            <p><strong>Vocabulary shift.</strong> The baseline can only score words it saw in training. A Hinglish &ldquo;KYC (know your customer) pending, click the link&rdquo; scam is made of words it never
              saw ({pct(f.unknownNew)} of the words in our 2026 scams, against {pct(f.unknownOld)} in old scams), and an unknown word counts as zero.</p>
            <p>With nothing it knows, it falls back to its starting scores, which favour &ldquo;legitimate&rdquo; ({pct(i.default_proba.legitimate)}) because most training SMS (short message service texts) are
              legitimate. So it is not unsure about new scams, it is <strong>confidently wrong</strong>: {f.below02} of {f.scamCount} score below 0.2.</p>
            <p><strong>The LLM (large language model) held up</strong> because it reads intent, not a word list: urgency plus a link plus a request for money or an OTP (one-time password) is phishing in any language mix.
              Every Claude run caught {pct(f.minLlmNewRecall)} or more.</p>
          </>}>
          <EvidenceGroup>
            <Evidence id="score-dist" icon={<ChartBarIcon />} title="Where the baseline scores each scam" hint="2026 scams against old phishing SMS, by phishing-score bucket">
              <ScoreDistPanel site={site} />
            </Evidence>
            <Evidence id="unknown" icon={<TranslateIcon />} title="A third of their words are new" hint="Share of words outside the baseline's dictionary">
              <UnknownWordsPanel site={site} />
            </Evidence>
            <Evidence id="scorer" icon={<KeyboardIcon />} title="Score any SMS yourself" hint="Type a message and watch which words push it, with Claude's recorded answers for the examples">
              <Scorer presets={site.presets} caseBand={settings.case_band} />
            </Evidence>
          </EvidenceGroup>
        </Question>

        <Question id="q-91-4b" tag="91.4 (b)" question="Design a cascade: the baseline classifies every message, and only messages with a phishing probability between 0.2 and 0.8 (12% of traffic) go to the LLM. Compute the monthly cost of the cascade."
          answer={<>
            <Formula>per million = ₹{int(cp.perMillion[LR])} + {pct(cp.share)} × ₹{int(cp.perMillion[LLM])} = ₹{int(cp.perMillion[LR] + cp.share * cp.perMillion[LLM])}<br />
              per month = {millions} × ₹{int(cp.perMillion[LR] + cp.share * cp.perMillion[LLM])} = <strong>{inr(cc.monthly_cost_cascade_inr)}</strong>, {pct(cp.saving)} less than an LLM (large language model) on everything</Formula>
            <p><strong>Measured, it has a blind spot.</strong> The 0.2–0.8 band sends {pct(f.caseCascade.share, 1)} of old SMS (short message service) traffic to Claude Haiku ({inr(f.caseCascade.bill)} a month) but
              catches only {pct(f.caseCascade.recall)} of 2026 scams: the {f.below02} scored below 0.2 never reach Claude. Widening the lower edge to 0.05 sends {pct(f.rec.share, 1)},
              costs {inr(f.rec.bill)} a month and catches {pct(f.rec.recall)}.</p>
          </>}>
          <EvidenceGroup>
            <Evidence id="lab" icon={<FlaskIcon />} title="Cascade lab" hint="Drag the band over every message we tested and watch recall, false alarms, macro-F1 (the average F1 score of the three boxes) and the bill change">
              <CascadeLab rows={site.labRows} costs={site.costs} caseBand={settings.case_band} />
            </Evidence>
            <Evidence id="sweep" icon={<TableIcon />} title="Band sweep" hint="Four bands with Claude Haiku 5.5 few-shot inside">
              <SweepTable site={site} />
            </Evidence>
          </EvidenceGroup>
        </Question>

        <Question id="q-91-4c" tag="91.4 (c)" question="Explain how the LLM's labels could be used to retrain the baseline every week, and the risk of training on its mistakes."
          answer={<>
            <p><strong>How.</strong> Every week, the messages Claude, our LLM (large language model), labelled join the training set, new ones weighted up, and the same code re-fits TF-IDF (term frequency–inverse document frequency) and the weights. New words
              such as &ldquo;upi&rdquo; and &ldquo;karein&rdquo; get columns, so the baseline learns the pattern and fewer messages need Claude.</p>
            <p><strong>The risk.</strong> The baseline learns Claude&apos;s mistakes and repeats them with confidence, and confident messages are never routed back, so the error is
              never corrected. Measured with new SMS (short message service texts) weighted 10×: recall on next week&apos;s scams rises from {pct(f.retrainBefore)} to {pct(f.retrainBest)} with clean labels, but
              only to {pct(f.retrainNoisy)} if a quarter of Claude&apos;s phishing labels are wrong, while old-SMS macro-F1 (the average F1 score of the three boxes) stays between {f3(f.retrainF1Min)} and {f3(f.retrainF1Max)}.</p>
            <p><strong>Controls.</strong> A human-checked sample every week, a fixed human-labelled test set, and alerts when the routed share jumps.</p>
          </>}>
          <EvidenceGroup>
            <Evidence id="retrain-flow" icon={<ArrowsClockwiseIcon />} title="How the weekly retrain works" hint="The loop, and what wrong labels do to it">
              <RetrainFlow site={site} />
            </Evidence>
            <Evidence id="retrain" icon={<FlaskIcon />} title="Retrain lab" hint="Pick the share of wrong labels and the weight on new messages">
              <RetrainLab grid={site.retrain} />
            </Evidence>
          </EvidenceGroup>
        </Question>
      </TaskSection>

      <TaskSection id="task-91-5" num="91.5" title="Choosing a model">
        <Question id="q-91-5" tag="91.5" question="List four conditions under which a classical model is the better choice, and two under which an LLM is clearly better."
          answer={<div className="grid gap-6">
            <div className="grid gap-3">
              <p className="font-medium text-foreground">A classical model is the better choice when</p>
              <Bullets tone="lr" items={[
                <>volume is high and the margin per message thin: {inr(f.lrMonthly)} against {inr(f.caseLlmMonthly)} a month for 2 million SMS (short message service texts);</>,
                <>latency matters: {ms(f.lrP95)} (milliseconds) against {ms(f.hfP95)} (seconds) at p95 (the 95th percentile: 95 of 100 answers come faster), fast enough to filter before the SMS reaches the user;</>,
                <>labelled data is plentiful and the patterns are stable: on old SMS it scores {f3(f.lrMacro)} macro-F1 (the average F1 score of the three boxes), close to the LLMs (large language models);</>,
                <>data must stay in-house, or every decision must be auditable through its word weights.</>,
              ]} />
            </div>
            <div className="grid gap-3">
              <p className="font-medium text-foreground">An LLM is clearly better when</p>
              <Bullets tone="llm" items={[
                <>patterns change faster than you can label them: on 2026 scams {pct(f.lrNewRecall)} against {pct(f.minLlmNewRecall)} or more;</>,
                <>the slice is small and a miss is expensive: on the uncertain {pct(f.rec.share)} of traffic, {inr(f.rec.bill)} a month lifts recall to {pct(f.rec.recall)}.</>,
              ]} />
            </div>
          </div>}>
          <EvidenceGroup>
            <Evidence id="alternatives" icon={<ScalesIcon />} title="Could a better classical model change the choice?"
              hint="Eleven setups fitted on the training SMS only: class weights, character n-grams (runs of n letters), naive Bayes and more">
              <Alternatives site={site} />
            </Evidence>
          </EvidenceGroup>
        </Question>
      </TaskSection>

      <Recommendation site={site} />

      <section className="section pb-24 sm:pb-32">
        <div className="card-soft relative grid justify-items-center gap-5 overflow-hidden px-6 py-16 text-center">
          <div aria-hidden className="bg-grid absolute inset-0 -z-10" />
          <h2 className="heading-lg max-w-2xl">Every message, every answer, every reason.</h2>
          <p className="lede max-w-xl">Search all {int(f.messages)} messages and see what the baseline and each Claude run decided, and why.</p>
          <Button asChild size="lg" className="h-11 rounded-full px-5 text-[15px]">
            <Link href="/explorer/">Open the explorer <ArrowRightIcon weight="bold" data-icon="inline-end" /></Link>
          </Button>
        </div>
      </section>
    </>
  )
}
