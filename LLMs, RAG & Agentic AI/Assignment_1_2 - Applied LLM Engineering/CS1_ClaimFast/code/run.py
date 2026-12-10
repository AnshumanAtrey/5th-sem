"""Run prompts against the model and log every raw response with token counts and latency.
Resumable: messages already in an output file are skipped, so a re-run after a quota stop continues.

  python run.py --split dev  --runs 1                 # tune on dev
  python run.py --split test --runs 3                 # final experiment, all prompts
  python run.py --split test --runs 3 --prompts zero_shot cot
  python run.py --estimate                            # token budget from the dev logs
"""
import argparse, hashlib, json, sys, time
from datetime import datetime, timezone
from common import OUTPUTS, PROMPTS, DATA, load
from prompts import PROMPT_NAMES, COT_PROMPTS, VERSION, fill
import llm

MAX_TOKENS = {"cot": 900, "few_shot_cot_k5": 900}          # room for reasoning; JSON-only prompts need far less
DEFAULT_MAX = 300


def out_file(prompt, split, run):
    return OUTPUTS / "raw" / prompt / f"{split}_run{run}.jsonl"


def done_ids(path):
    if not path.exists():
        return set()
    return {json.loads(l)["id"] for l in path.read_text().splitlines() if l.strip()}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_config(split, runs, prompts, hashes):
    cfg = {"model": llm.MODEL, "provider": llm.PROVIDER, "request_settings": llm.SETTINGS,
           "max_tokens": {p: MAX_TOKENS.get(p, DEFAULT_MAX) for p in prompts}, "prompt_version": VERSION,
           "prompt_sha256": hashes,
           "data_sha256": {s: sha(DATA / f"{s}.jsonl") for s in ("dev", "test")}, "runs": runs, "split": split,
           "price_usd_per_1m": {"input": llm.PRICE_IN, "output": llm.PRICE_OUT},
           "written_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    (OUTPUTS / f"run_config_{split}.json").write_text(json.dumps(cfg, indent=2) + "\n")


def check_resumable(split, runs, hashes):
    """A resumed file must hold only rows from this model and this exact prompt text,
    otherwise two experiments merge without a trace (resuming skips every id already in the file)."""
    for p, h in hashes.items():
        for r in range(1, runs + 1):
            path = out_file(p, split, r)
            if not path.exists():
                continue
            for l in path.read_text().splitlines():
                if not l.strip():
                    continue
                row = json.loads(l)
                if not row["model"].startswith(llm.MODEL):
                    raise SystemExit(f"{path} holds {row['model']} rows but the model is {llm.MODEL}: "
                                     "give each model its own folder with CLAIMFAST_OUTPUTS=...")
                if row.get("prompt_sha256") != h:
                    raise SystemExit(f"{path} was written with other {p} prompt text: archive it before re-running")


def run(split, runs, prompts):
    recs = load(split)
    # read each prompt once: a prompt file rebuilt mid-run can't leak into this run, and the logged hash is of the
    # exact text that was sent
    raw = {p: (PROMPTS / f"{p}.txt").read_bytes() for p in prompts}
    texts = {p: b.decode("utf-8") for p, b in raw.items()}
    hashes = {p: hashlib.sha256(b).hexdigest() for p, b in raw.items()}
    check_resumable(split, runs, hashes)
    write_config(split, runs, prompts, hashes)
    total = len(recs) * runs * len(prompts)
    n = sum(len(done_ids(out_file(p, split, r))) for r in range(1, runs + 1) for p in prompts)
    print(f"{split}: {len(prompts)} prompts x {runs} runs x {len(recs)} messages = {total} calls, {n} already done")
    for r in range(1, runs + 1):          # finish run 1 of every prompt before starting run 2
        for p in prompts:
            path = out_file(p, split, r)
            path.parent.mkdir(parents=True, exist_ok=True)
            have = done_ids(path)
            for rec in recs:
                if rec["id"] in have:
                    continue
                try:
                    res = llm.chat(fill(texts[p], rec), max_tokens=MAX_TOKENS.get(p, DEFAULT_MAX))
                except llm.QuotaExhausted as e:
                    print(f"\nstopped: {e}\nre-run the same command later to continue ({n}/{total} done)")
                    sys.exit(2)
                row = {"id": rec["id"], "prompt": p, "prompt_sha256": hashes[p], "run": r, "split": split, "response": res["text"],
                       "finish_reason": res["finish_reason"], "usage": res["usage"], "latency_s": res["latency_s"],
                       "model": res["model"], "request_id": res["request_id"],
                       "ratelimit": res["ratelimit"], "ts": time.time()}
                with path.open("a") as f:
                    f.write(json.dumps(row, ensure_ascii=False) + "\n")
                n += 1
                u = res["usage"]
                print(f"\r[{n}/{total}] {p} run{r} {rec['id']}  in={u.get('prompt_tokens')} out={u.get('completion_tokens')} "
                      f"{res['latency_s']:.2f}s  left: req={res['ratelimit'].get('anthropic-ratelimit-requests-remaining')} "
                      f"tok={res['ratelimit'].get('anthropic-ratelimit-tokens-remaining')}   ", end="", flush=True)
    print(f"\ndone: {n}/{total}")


def estimate():
    """Token budget for the final run (60 test messages x prompts x 3 runs) from the dev logs."""
    tot_tok, tot_cost = 0, 0.0
    print(f"{'prompt':18} {'in/msg':>7} {'out/msg':>8} {'calls':>6} {'tokens':>10} {'USD':>7}")
    for p in PROMPT_NAMES:
        rows = [json.loads(l) for l in out_file(p, "dev", 1).read_text().splitlines()] if out_file(p, "dev", 1).exists() else []
        if not rows:
            continue
        i = sum(r["usage"]["prompt_tokens"] for r in rows) / len(rows)
        o = sum(r["usage"]["completion_tokens"] for r in rows) / len(rows)
        calls = 60 * 3
        tot_tok += (i + o) * calls
        tot_cost += llm.cost_usd(i * calls, o * calls)
        print(f"{p:18} {i:7.0f} {o:8.0f} {calls:6} {(i + o) * calls:10,.0f} {llm.cost_usd(i * calls, o * calls):7.3f}")
    print(f"{'total':18} {'':7} {'':8} {'':6} {tot_tok:10,.0f} {tot_cost:7.3f}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", choices=["dev", "test"], default="dev")
    ap.add_argument("--runs", type=int, default=1)
    ap.add_argument("--prompts", nargs="*", default=PROMPT_NAMES, choices=PROMPT_NAMES)
    ap.add_argument("--estimate", action="store_true")
    a = ap.parse_args()
    estimate() if a.estimate else run(a.split, a.runs, a.prompts)
