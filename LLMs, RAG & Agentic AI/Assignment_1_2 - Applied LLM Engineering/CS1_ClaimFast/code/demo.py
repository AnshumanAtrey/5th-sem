"""Demo: one test message through prompts A, B (k=8), C and D, from the logged run-1 outputs (no new API calls).
  python demo.py            # auto-picks the message where the prompts disagree most
  python demo.py --id T12   # a specific message
writes ../demo/demo_<id>.html and, with --png, a full-page screenshot next to it."""
import argparse, html, json, subprocess
from common import KEYS, OUTPUTS, ROOT, field_correct, load
from parse import parse
from prompts import COT_PROMPTS, LABEL
import llm

SHOW = ["zero_shot", "few_shot_k8", "cot", "few_shot_cot_k5"]
TOOLS = ROOT.parent / "tools"


def outputs(pid):
    res = {}
    for p in SHOW:
        f = OUTPUTS / "raw" / p / "test_run1.jsonl"
        rows = {json.loads(l)["id"]: json.loads(l) for l in f.read_text().splitlines()} if f.exists() else {}
        if pid in rows:
            res[p] = rows[pid]
    return res


def pick(recs):
    """The message where A, B8 and C disagree the most on claim_type/urgency, preferring ambiguous ones."""
    best, best_score = None, -1
    for r in recs:
        outs = outputs(r["id"])
        if len(outs) < 3:
            continue
        preds = [parse(o["response"], p in COT_PROMPTS)["pred"] or {} for p, o in outs.items()]
        labels = {(x.get("claim_type"), x.get("urgency")) for x in preds}
        right = sum(x.get("claim_type") == r["gold"]["claim_type"] for x in preds)
        score = len(labels) * 10 + ("ambiguous_theft_glass" in r["tags"]) * 5 + (0 < right < len(preds)) * 3
        if score > best_score:
            best, best_score = r, score
    return best


CSS = """body{font-family:-apple-system,"Helvetica Neue",Arial,sans-serif;background:#f6f7f9;color:#1d2433;margin:0;padding:24px}
h1{font-size:20px;margin:0 0 4px} .sub{color:#5b6475;font-size:13px;margin-bottom:16px}
.msg{background:#fff;border:1px solid #dfe3ea;border-radius:10px;padding:14px 16px;margin-bottom:16px}
.msg pre{white-space:pre-wrap;font-family:inherit;font-size:15px;margin:6px 0 0}
.grid{display:grid;grid-template-columns:repeat(2,1fr);gap:14px}
.card{background:#fff;border:1px solid #dfe3ea;border-radius:10px;padding:12px 14px}
.card h2{font-size:15px;margin:0 0 2px} .meta{color:#5b6475;font-size:12px;margin-bottom:8px}
.raw{background:#f3f5f9;border-radius:6px;padding:8px;font:12px/1.4 Menlo,monospace;white-space:pre-wrap;max-height:230px;overflow:hidden}
table{border-collapse:collapse;width:100%;font-size:12.5px;margin-top:8px} td,th{border-bottom:1px solid #eceff4;padding:3px 4px;text-align:left}
.ok{color:#137a3a;font-weight:600} .no{color:#b42318;font-weight:600} .score{font-size:13px;font-weight:600;margin-top:6px}"""


def page(rec, outs):
    g = rec["gold"]
    cards = []
    for p, o in outs.items():
        res = parse(o["response"], p in COT_PROMPTS)
        pred = res["pred"] or {}
        rows, right = [], 0
        for k in KEYS:
            pv = pred.get(k, "—") if res["pred"] else "—"
            ok = bool(res["pred"]) and (field_correct(k, pv, g[k]) if k not in ("claim_type", "urgency") else pv == g[k])
            right += ok
            rows.append(f"<tr><td>{k}</td><td>{html.escape(json.dumps(pv, ensure_ascii=False))}</td>"
                        f"<td class={'ok' if ok else 'no'}>{'✓' if ok else '✗'}</td></tr>")
        u = o.get("usage") or {}
        cost = 1000 * llm.cost_usd(u.get("prompt_tokens", 0), u.get("completion_tokens", 0))
        cards.append(f"""<div class=card><h2>{html.escape(LABEL[p])}</h2>
<div class=meta>{u.get('prompt_tokens')} tokens in · {u.get('completion_tokens')} out · {o['latency_s']:.2f}s · ${cost:.3f} per 1,000 such messages</div>
<div class=raw>{html.escape(o['response'][:1200])}</div>
<table><tr><th>field</th><th>model</th><th></th></tr>{''.join(rows)}</table>
<div class=score>{right}/{len(KEYS)} correct · JSON {'valid' if res['schema_ok'] else 'INVALID'}</div></div>""")
    gold = ", ".join(f"{k}={json.dumps(v, ensure_ascii=False)}" for k, v in g.items())
    return f"""<!doctype html><html><head><meta charset=utf-8><title>ClaimFast demo {rec['id']}</title><style>{CSS}</style></head><body>
<h1>ClaimFast · one message through every prompt</h1>
<div class=sub>{html.escape(llm.MODEL)} via the {llm.PROVIDER} · thinking {llm.SETTINGS['thinking']} · temperature {llm.SETTINGS['temperature']} · test message {rec['id']} ({', '.join(rec['tags'])}) · logged run 1</div>
<div class=msg><b>received {rec['received_date']} via {rec['channel']} ({rec['sender']})</b><pre>{html.escape(rec['message'])}</pre>
<div class=meta style="margin-top:8px">gold: {html.escape(gold)}</div></div>
<div class=grid>{''.join(cards)}</div></body></html>"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--id", nargs="*")
    ap.add_argument("--png", action="store_true")
    a = ap.parse_args()
    recs = {r["id"]: r for r in load("test")}
    chosen = [recs[i] for i in a.id] if a.id else [pick(list(recs.values()))]
    (ROOT / "demo").mkdir(exist_ok=True)
    for rec in chosen:
        out = ROOT / "demo" / f"demo_{rec['id']}.html"
        out.write_text(page(rec, outputs(rec["id"])))
        print("wrote", out)
        if a.png:
            subprocess.run(["node", str(TOOLS / "screenshot.mjs"), str(out), str(out.with_suffix(".png"))], check=True)
            print("wrote", out.with_suffix(".png"))


if __name__ == "__main__":
    main()
