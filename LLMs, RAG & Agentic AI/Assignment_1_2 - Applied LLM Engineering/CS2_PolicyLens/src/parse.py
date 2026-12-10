"""Stage 1 - parse. Page-level text blocks in reading order (two-column aware), tables as markdown,
scanned pages detected and sent to Tesseract OCR."""
import io, re, statistics, subprocess
from dataclasses import dataclass, field
import pymupdf

pymupdf.no_recommend_layout()          # keep the ingestion log free of PyMuPDF's install hint


@dataclass
class Block:
    text: str
    bbox: tuple
    size: float = 0.0
    bold: bool = False
    kind: str = "text"            # text | heading | table
    lines: list = field(default_factory=list)   # (y0, y1) per text line, for line-level header/footer removal


@dataclass
class Page:
    number: int                   # 1-based physical page
    width: float
    height: float
    blocks: list = field(default_factory=list)
    method: str = "native"        # native | ocr
    ocr_conf: float | None = None
    ocr_reason: str = ""          # scanned | garbled text layer
    columns: int = 1
    tables: int = 0
    raw_text: str = ""            # text before cleaning, kept for the before/after check


def _native_blocks(page):
    out = []
    for b in page.get_text("dict", flags=pymupdf.TEXTFLAGS_TEXT)["blocks"]:
        if b.get("type") != 0:
            continue
        lines, ys, sizes = [], [], []
        bold_chars = all_chars = 0
        for line in b["lines"]:
            t = "".join(s["text"] for s in line["spans"])
            if t.strip():
                lines.append(t.strip("\n"))
                ys.append((line["bbox"][1], line["bbox"][3]))
            for s in line["spans"]:
                n = len(s["text"].strip())
                sizes += [s["size"]] * n
                all_chars += n
                bold_chars += n if s["flags"] & 16 else 0
        if lines:
            out.append(Block("\n".join(lines), tuple(b["bbox"]), statistics.median(sizes) if sizes else 0.0,
                             all_chars > 0 and bold_chars / all_chars > 0.6, lines=ys))
    return out


def _tables(page):
    """Tables found from ruling lines / text alignment, returned as (bbox, markdown)."""
    try:
        found = page.find_tables()
    except Exception:
        return []
    res = []
    for t in found.tables:
        try:
            rows = [[(c or "").replace("\n", " ").strip() for c in r] for r in t.extract()]
        except Exception:
            continue
        rows = [r for r in rows if any(r)]
        if len(rows) < 2 or max(len(r) for r in rows) < 2:
            continue
        width = max(len(r) for r in rows)
        rows = [r + [""] * (width - len(r)) for r in rows]
        md = ["| " + " | ".join(rows[0]) + " |", "|" + "---|" * width] + ["| " + " | ".join(r) + " |" for r in rows[1:]]
        res.append((tuple(t.bbox), "\n".join(md)))
    return res


def _overlap(a, b):
    x0, y0, x1, y1 = max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])
    if x1 <= x0 or y1 <= y0:
        return 0.0
    area = (a[2] - a[0]) * (a[3] - a[1])
    return (x1 - x0) * (y1 - y0) / area if area else 0.0


def reading_order(blocks, width):
    """Single column: top to bottom. Two columns: inside each band between full-width blocks,
    the whole left column, then the whole right column."""
    mid, pad = width / 2, 0.04 * width
    full = [b for b in blocks if b.bbox[0] < mid - pad and b.bbox[2] > mid + pad]
    left = [b for b in blocks if b not in full and b.bbox[2] <= mid + pad]
    right = [b for b in blocks if b not in full and b not in left]
    chars = lambda bs: sum(len(b.text) for b in bs)
    total = chars(blocks) or 1
    if not (len(left) >= 2 and len(right) >= 2 and chars(left) > 0.2 * total and chars(right) > 0.2 * total):
        return sorted(blocks, key=lambda b: (round(b.bbox[1], 1), b.bbox[0])), 1
    out, cut = [], -1.0
    for sep in sorted(full, key=lambda b: b.bbox[1]) + [None]:
        stop = sep.bbox[1] if sep else float("inf")
        band = lambda bs: sorted((b for b in bs if cut <= b.bbox[1] < stop), key=lambda b: b.bbox[1])
        out += band(left) + band(right)
        if sep:
            out.append(sep)
            cut = sep.bbox[1]
    return out, 2


def _ocr(page, dpi, lang):
    """Tesseract on the rendered page -> blocks (bbox in PDF points) and the mean word confidence."""
    png = page.get_pixmap(dpi=dpi).tobytes("png")
    tsv = subprocess.run(["tesseract", "stdin", "stdout", "-l", lang, "--psm", "3", "tsv"], input=png,
                         capture_output=True, check=True).stdout.decode("utf-8", "replace")
    scale, words, groups = 72 / dpi, [], {}
    for line in tsv.splitlines()[1:]:
        p = line.split("\t")
        if len(p) < 12 or not p[11].strip():
            continue
        conf = float(p[10])
        if conf < 0:
            continue
        words.append(conf)
        key = (int(p[2]), int(p[3]))                    # block, paragraph
        x, y, w, h = (int(v) * scale for v in p[6:10])
        g = groups.setdefault(key, {"lines": {}, "ys": {}, "bbox": [x, y, x + w, y + h]})
        g["lines"].setdefault(int(p[4]), []).append(p[11])
        y0, y1 = g["ys"].get(int(p[4]), (y, y + h))
        g["ys"][int(p[4])] = (min(y0, y), max(y1, y + h))
        bb = g["bbox"]; bb[0], bb[1], bb[2], bb[3] = min(bb[0], x), min(bb[1], y), max(bb[2], x + w), max(bb[3], y + h)
    blocks = [Block("\n".join(" ".join(ws) for _, ws in sorted(g["lines"].items())), tuple(g["bbox"]),
                    lines=[g["ys"][k] for k in sorted(g["lines"])]) for _, g in sorted(groups.items())]
    return blocks, (statistics.mean(words) if words else 0.0)


def garbled(text, threshold):
    """A broken text layer (e.g. a legacy Hindi font mapped to Latin letters) is full of case flips inside
    words ('rfarTjf', 'cJA'). Share of such words: ~0.25 on those pages vs <= 0.05 on real pages here."""
    toks = re.findall(r"[A-Za-z]{3,}", text)
    return len(toks) >= 40 and sum(bool(re.search(r"[a-z][A-Z]", w)) for w in toks) / len(toks) > threshold


def parse_pdf(path, cfg):
    """-> list[Page]. cfg is the 'parse' section of config.yaml."""
    doc = pymupdf.open(path)
    pages, sizes = [], []
    for page in doc:
        w, h = page.rect.width, page.rect.height
        native = page.get_text().strip()
        pg = Page(page.number + 1, w, h, raw_text=native)
        # scanned = almost no text layer, or a page-sized image carrying only a stamp/header worth of text
        img_area = sum(max(0, min(r[2], w) - max(r[0], 0)) * max(0, min(r[3], h) - max(r[1], 0))
                       for r in (i["bbox"] for i in page.get_image_info())) / (w * h)
        scanned = (len(native) < cfg["min_chars_native"] and (img_area > 0.3 or not native)) or \
                  (img_area > 0.6 and len(native) < 400)
        bad_layer = not scanned and garbled(native, cfg["garbled_case_flip_share"])
        if scanned or bad_layer:
            pg.method, pg.ocr_reason = "ocr", ("garbled text layer" if bad_layer else "scanned")
            pg.blocks, pg.ocr_conf = _ocr(page, cfg["ocr_dpi"], cfg["ocr_lang"])
            pg.raw_text = "\n".join(b.text for b in pg.blocks)
        else:
            blocks = _native_blocks(page)
            tabs = _tables(page)
            if tabs:
                blocks = [b for b in blocks if not any(_overlap(b.bbox, tb) > 0.5 for tb, _ in tabs)]
                blocks += [Block(md, tb, kind="table") for tb, md in tabs]
                pg.tables = len(tabs)
            pg.blocks, pg.columns = reading_order(blocks, w)
            sizes += [b.size for b in pg.blocks if b.kind == "text" and b.size]
        pages.append(pg)
    body = statistics.median(sizes) if sizes else 0.0
    for pg in pages:                      # headings: short, larger-than-body or bold, not ending like a sentence
        for b in pg.blocks:
            if b.kind != "text" or len(b.text) > 160 or b.text.count("\n") > 2:
                continue
            bigger = body and b.size >= body * cfg["heading_size_ratio"]
            if (bigger or b.bold) and not re.search(r"[.;,:]\s*$", b.text) and re.search(r"[A-Za-z]{3}", b.text):
                b.kind = "heading"
    return pages
