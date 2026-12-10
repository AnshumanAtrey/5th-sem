"""Stage 2 - clean. Remove running headers/footers and page numbers, repair hyphenation, normalise whitespace.
Returns a report of exactly what was removed so it can be checked that nothing real was deleted."""
import difflib, re, unicodedata
from collections import Counter

PAGE_NO = re.compile(r"^\s*(page\s*)?[-–—]?\s*\d{1,4}\s*[-–—]?\s*((of|/)\s*\d{1,4})?\s*$", re.I)
BULLET = re.compile(r"^\s*([•\-–*●▪]|\(?[a-z0-9ivx]{1,4}[).]|\d+(\.\d+)+)\s")


def _key(line):
    """Comparable form of a header/footer line: digits -> #, no spaces or punctuation (OCR'd running heads come
    out as 'GAZETTEOF INDIA' on one page and 'GAZETTE OF INDIA :' on the next)."""
    low = line.lower()
    if len(line.strip()) <= 50:          # "Page 3 of 16": numbers vary, the line doesn't. long lines keep their
        low = re.sub(r"\d+", "#", low)  # digits, so footnotes ("1 Amended vide circular ...") never look alike
    return re.sub(r"[^a-z0-9#]", "", low)


def normalise(text):
    text = unicodedata.normalize("NFKC", text).replace("­", "").replace("​", "")
    text = re.sub(r"(\w)-\n(?=[a-z])", r"\1", text)            # regu-\nlation -> regulation
    lines = [re.sub(r"[ \t]+", " ", l).strip() for l in text.split("\n")]
    out = []
    for l in lines:                                          # join wrapped lines, keep list items on their own line
        if not l:
            continue
        if out and not BULLET.match(l) and not re.search(r"[.:;]$", out[-1]) and not out[-1].startswith("|"):
            out[-1] += " " + l
        else:
            out.append(l)
    return "\n".join(out)


def _same_line(a, b):
    """Same running head despite OCR noise: overall similarity >= 0.75, or a long shared core
    (junk glued to the front: 'fcccccccthegazetteofindia...' vs 'thegazetteofindia...')."""
    m = difflib.SequenceMatcher(None, a, b, autojunk=False)
    if abs(len(a) - len(b)) <= 0.4 * max(len(a), len(b)) and m.ratio() >= 0.75:
        return True
    short = min(len(a), len(b))
    return short >= 15 and m.find_longest_match(0, len(a), 0, len(b)).size >= 0.7 * short


def devanagari_share(text):
    letters = [ch for ch in text if ch.isalpha()]
    return sum("\u0900" <= ch <= "\u097f" for ch in letters) / len(letters) if letters else 0.0


def clean_document(pages, cfg):
    """Edits the pages' blocks in place. cfg is the 'clean' section of config.yaml."""
    n = len(pages)
    edge = cfg["edge_zone"]
    seen = Counter()
    def edge_lines(pg, b):
        """(line, is it inside the top/bottom zone?) using each line's own position when known."""
        lines = b.text.split("\n")
        ys = b.lines if len(b.lines) == len(lines) else [(b.bbox[1], b.bbox[3])] * len(lines)
        # a running header STARTS in the top zone, a footer ENDS in the bottom one (Gazette headers straddle 9%)
        return [(l, "top" if y0 <= pg.height * edge else "bottom" if y1 >= pg.height * (1 - edge) else "")
                for l, (y0, y1) in zip(lines, ys)]

    # edge lines are clustered fuzzily (ratio >= 0.75), because OCR mangles the same running head differently
    # on every page ("[Paxr Sec. 300", "[Parr II—Sac, 343)"); a cluster seen on enough pages is boilerplate
    reps, cluster_of = [], {}
    for pg in pages:
        keys = set()
        for b in pg.blocks:
            if b.kind == "table":
                continue
            for l, zone in edge_lines(pg, b):
                k = _key(l)
                if not (zone and len(k) > 3):
                    continue
                if (zone, k) not in cluster_of:
                    # fuzzy only for running heads (top): OCR mangles them. footers/footnotes (bottom) must match
                    # exactly, otherwise different footnotes ("1 Amended vide circular ...") would merge
                    hit = next((i for i, (z, r) in enumerate(reps) if z == zone and (r == k or (zone == "top" and _same_line(r, k)))), None)
                    if hit is None:
                        reps.append((zone, k)); hit = len(reps) - 1
                    cluster_of[(zone, k)] = hit
                keys.add(cluster_of[(zone, k)])
        seen.update(keys)
    boiler_ids = {c for c, cnt in seen.items() if n >= 3 and cnt >= max(3, cfg["repeat_share"] * n)}
    boiler = {zk for zk, c in cluster_of.items() if c in boiler_ids}
    removed, chars_before, chars_after, boiler_chars, hindi = Counter(), 0, 0, 0, 0
    for pg in pages:
        kept = []
        for b in pg.blocks:
            chars_before += len(b.text)
            if devanagari_share(b.text) > cfg["max_devanagari_share"]:   # Hindi twin of the English text: the
                hindi += 1                                                # English-only embedder can't use it
                continue
            if b.kind != "table":
                lines = []
                for l, zone in edge_lines(pg, b):
                    if zone and ((zone, _key(l)) in boiler or PAGE_NO.match(l)):
                        removed[l.strip()[:80]] += 1
                        boiler_chars += len(l)
                        continue
                    lines.append(l)
                b.text = normalise("\n".join(lines))
            if b.text.strip():
                kept.append(b)
                chars_after += len(b.text)
        pg.blocks = kept
    return {"pages": n, "boilerplate_patterns": sorted(k for _, k in boiler)[:15], "removed_lines": sum(removed.values()),
            "removed_examples": removed.most_common(8), "chars_before": chars_before, "chars_after": chars_after,
            "removed_share": round(boiler_chars / chars_before, 4) if chars_before else 0.0, "hindi_blocks_skipped": hindi}
