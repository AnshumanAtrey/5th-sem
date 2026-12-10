"""Step 6: the cascade (Task 91.4b) for real, on both message sets, for each LLM's few-shot answers.
Also sweeps the band: the case's 0.2-0.8 band misses new scams the baseline is confidently wrong about.
Then tries other baseline setups (class weights, character n-grams, naive Bayes...) alone and inside the case's band."""
import pandas as pd

from config.settings import CASCADE_BAND, LLM_MODELS, PREDICTIONS
from src.baseline import alternatives
from src.cascade import router
from src.data import prepare
from src.evaluation import compare
from src.io_utils import save_table
from src.llm import runner

BANDS = [CASCADE_BAND, (0.1, 0.8), (0.05, 0.8), (0.02, 0.8)]
MODE = "few_shot"


def main():
    usage = compare.usage_table().set_index("model")
    rows = []
    for model in LLM_MODELS:
        name = compare.run_name(model, MODE)
        if name not in usage.index:
            continue
        for set_name in ("test", "new_scam"):
            llm = runner.load(set_name, model, MODE)
            labels = dict(zip(llm["id"], llm["label"]))
            truth = prepare.load(set_name)
            lr = pd.read_csv(PREDICTIONS / f"{set_name}__tfidf_lr.csv")
            sweep = router.sweep(truth, lr, labels, usage.at[name, "inr_per_million"], BANDS)
            rows.append(sweep.assign(llm=name, set=set_name))
    out = pd.concat(rows, ignore_index=True)[["llm", "set", "band", "share_to_llm", "macro_F1", "phishing_recall",
                                              "inr_per_million", "inr_per_month"]]
    save_table(out, "ours_cascade_sweep")
    print(out.round(3).to_string(index=False))

    def haiku(set_name):
        d = runner.load(set_name, "claude-haiku-5-5", MODE)
        return dict(zip(d["id"], d["label"]))
    alt = alternatives.run(*(prepare.load(s) for s in ("train", "test", "new_scam")), haiku("new_scam"), haiku("test"))
    save_table(alt, "ours_baseline_alternatives")
    print(alt.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
