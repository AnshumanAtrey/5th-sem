"""Parsing-quality evidence.

  python parsing_check.py sample      # 10 random pages: page image + parsed/cleaned text side by side, for a manual check
  python parsing_check.py ocr         # OCR word accuracy: hand transcriptions in eval/ocr_truth/<doc>_p<N>.txt vs Tesseract,
                                      # plus a synthetic check (text-native pages rendered to images and OCR'd)
  python parsing_check.py clean DOC PAGE   # before / after cleaning for one page
"""
import difflib, random, re, sys
import pymupdf
from settings import ROOT, load_config
from parse import parse_pdf, _ocr
from clean import clean_document

OUT = ROOT / "eval" / "parsing_check"


def words(s):
    return re.findall(r"[a-z0-9]+", s.lower())


def word_accuracy(truth, hyp):
    """Share of the reference words that the OCR reproduced in order (difflib alignment)."""
    t, h = words(truth), words(hyp)
    m = difflib.SequenceMatcher(None, t, h, autojunk=False)
    return sum(b.size for b in m.get_matching_blocks()) / len(t) if t else 0.0, len(t)


def page_text(pages, number):
    pg = next(p for p in pages if p.number == number)
    return "\n\n".join(("[TABLE]\n" if b.kind == "table" else "[HEADING] " if b.kind == "heading" else "") + b.text
                       for b in pg.blocks), pg


def sample(cfg, n=10, seed=7):
    OUT.mkdir(parents=True, exist_ok=True)
    pdfs = sorted(cfg["paths"]["pdf_dir"].glob("*.pdf"))
    pool = [(p, i) for p in pdfs for i in range(pymupdf.open(p).page_count)]
    picks = sorted(random.Random(seed).sample(pool, n))
    lines = ["# manual parsing check: 10 random pages (seed 7)", "",
             "| # | document | page | method | columns | tables | chars | what the check found |", "|---|---|---|---|---|---|---|---|"]
    cache = {}
    for k, (pdf, i) in enumerate(picks, 1):
        if pdf not in cache:
            pages = parse_pdf(pdf, cfg["parse"]); clean_document(pages, cfg["clean"]); cache[pdf] = pages
        text, pg = page_text(cache[pdf], i + 1)
        stem = f"{k:02d}_{pdf.stem}_p{i + 1}"
        pymupdf.open(pdf)[i].get_pixmap(dpi=80).save(OUT / f"{stem}.png")
        (OUT / f"{stem}.txt").write_text(text + "\n")
        lines.append(f"| {k} | {pdf.stem} | {i + 1} | {pg.method}{f' (conf {pg.ocr_conf:.0f})' if pg.ocr_conf else ''} | "
                     f"{pg.columns} | {pg.tables} | {len(text)} | (to fill) |")
    (OUT / "README.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


def ocr(cfg):
    truth_dir = ROOT / "eval" / "ocr_truth"
    rows = ["| page | kind | reference words | word accuracy |", "|---|---|---|---|"]
    for f in sorted(truth_dir.glob("*.txt")) if truth_dir.exists() else []:
        doc, p = re.match(r"(.+)_p(\d+)\.txt$", f.name).groups()
        page = pymupdf.open(cfg["paths"]["pdf_dir"] / f"{doc}.pdf")[int(p) - 1]
        blocks, conf = _ocr(page, cfg["parse"]["ocr_dpi"], cfg["parse"]["ocr_lang"])
        acc, n = word_accuracy(f.read_text(), " ".join(b.text for b in blocks))
        rows.append(f"| {doc} p{p} | real scan, hand transcription (Tesseract mean conf {conf:.0f}) | {n} | {acc:.1%} |")
    rng = random.Random(11)
    native = [p for p in sorted(cfg["paths"]["pdf_dir"].glob("*.pdf")) if pymupdf.open(p)[0].get_text().strip()]
    for pdf in rng.sample(native, min(5, len(native))):
        d = pymupdf.open(pdf)
        i = rng.randrange(d.page_count)
        ref = d[i].get_text()
        if len(words(ref)) < 80:
            continue
        img = pymupdf.open("png", d[i].get_pixmap(dpi=150, colorspace=pymupdf.csGRAY).tobytes("png"))
        scan = pymupdf.open(); scan.insert_pdf(pymupdf.open("pdf", img.convert_to_pdf()))
        blocks, conf = _ocr(scan[0], cfg["parse"]["ocr_dpi"], cfg["parse"]["ocr_lang"])
        acc, n = word_accuracy(ref, " ".join(b.text for b in blocks))
        rows.append(f"| {pdf.stem} p{i + 1} | synthetic scan (150 dpi grey render of a text page, conf {conf:.0f}) | {n} | {acc:.1%} |")
    (ROOT / "eval" / "ocr_accuracy.md").write_text("# OCR word accuracy\n\n" + "\n".join(rows) + "\n")
    print("\n".join(rows))


def clean(cfg, doc, number):
    pdf = cfg["paths"]["pdf_dir"] / f"{doc}.pdf"
    pages = parse_pdf(pdf, cfg["parse"])
    before = "\n\n".join(b.text for b in next(p for p in pages if p.number == number).blocks)
    rep = clean_document(pages, cfg["clean"])
    after, _ = page_text(pages, number)
    OUT.mkdir(parents=True, exist_ok=True)
    md = (f"# cleaning: {doc} page {number}\n\nremoved in this document: {rep['removed_lines']} lines "
          f"({100 * rep['removed_share']:.1f}% of characters); boilerplate patterns: {rep['boilerplate_patterns']}\n\n"
          f"## before\n\n```\n{before[:3500]}\n```\n\n## after\n\n```\n{after[:3500]}\n```\n")
    (OUT / f"clean_before_after_{doc}_p{number}.md").write_text(md)
    print(md[:2500])


if __name__ == "__main__":
    cfg = load_config()
    cmd = sys.argv[1] if len(sys.argv) > 1 else "sample"
    {"sample": lambda: sample(cfg), "ocr": lambda: ocr(cfg),
     "clean": lambda: clean(cfg, sys.argv[2], int(sys.argv[3]))}[cmd]()
