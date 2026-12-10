"""Stage 3 - chunk. Two strategies over the same cleaned pages:
  fixed      token windows of `size` with `overlap` (baseline; ignores structure, can cut a table in half)
  structure  new section at every heading / numbered clause, packed to min..max tokens, tables never split mid-row
"""
import re
from dataclasses import dataclass
import tiktoken

# keywords in any case; a numbered clause must start with a capital ("18. NBFCs shall"), so margin notes like
# "24 of 1997." are not clause starts (v1.1 had re.I on the whole pattern, which let [A-Z] match lowercase)
CLAUSE = re.compile(r"^(?i:chapter|part|section|annex(?:ure)?|schedule|appendix)\b"
                    r"|^\d{1,2}(?:\.\d{1,2}){0,2}\.\s+(\(\d{1,2}\)\s+)?\(?[A-Z]"     # "18. NBFCs" / "1. (1) This Act"
                    r"|^\d{1,2}(?:\.\d{1,2}){1,2}\s+\(?[A-Z]")                          # "5.1 The" (no "6 THE GAZETTE")
NUM = re.compile(r"^\d{1,2}(\.\d{1,2}){0,2}\.?\s+")


@dataclass
class Chunk:
    text: str
    page_start: int
    page_end: int
    section_title: str
    has_table: bool
    n_tokens: int
    index: int = 0


class Tok:
    def __init__(self, name):
        self.enc = tiktoken.get_encoding(name)

    def n(self, s):
        return len(self.enc.encode(s, disallowed_special=()))

    def enc_(self, s):
        return self.enc.encode(s, disallowed_special=())

    def dec(self, ids):
        return self.enc.decode(ids)


def units(pages):
    """Reading-order units: (kind, text, page). Headings and clause starts open sections."""
    out = []
    for pg in pages:
        for b in pg.blocks:
            kind = b.kind
            if kind == "text" and CLAUSE.match(b.text) and len(b.text.split("\n")[0]) < 200:
                kind = "clause"
            out.append((kind, b.text, pg.number))
    return out


def _title(kind, text):
    """Heading -> its text. Clause -> number + its first sentence ('18. Risk weights' not just '18.')."""
    lines = text.split("\n")
    first = lines[0].strip()
    if NUM.fullmatch(first + " ") and len(lines) > 1:     # the clause number sits on its own line
        first = f"{first} {lines[1].strip()}"
    if kind == "heading":
        return first[:100]
    num = NUM.match(first)
    rest = first[num.end():] if num else first
    return ((num.group(0) if num else "") + re.split(r"(?<=[.:;])\s", rest)[0])[:100].strip()


def _section(heading, clause):
    return f"{heading} › {clause}" if heading and clause and heading != clause else (clause or heading)


def fixed_chunks(us, tok, size, overlap):
    ids, pages, heads, tables = [], [], [], []
    heading = clause = ""
    for kind, text, page in us:
        if kind == "heading":
            heading, clause = _title(kind, text), ""
        elif kind == "clause":
            clause = _title(kind, text)
        current = _section(heading, clause)
        t = tok.enc_(text + "\n\n")
        ids += t
        pages += [page] * len(t)
        heads += [current] * len(t)
        tables += [kind == "table"] * len(t)
    out, step, i = [], size - overlap, 0
    while i < len(ids):
        j = min(i + size, len(ids))
        if len(ids) - j < size * 0.3:          # don't leave a tiny tail: fold it into this window
            j = len(ids)
        out.append(Chunk(tok.dec(ids[i:j]).strip(), pages[i], pages[j - 1], heads[i] or heads[j - 1],
                         any(tables[i:j]), j - i))
        if j == len(ids):
            break
        i += step
    return out


def _split_table(text, tok, target):
    """Row groups of about `target` tokens (balanced, so no tiny leftover group), header row repeated in each."""
    rows = text.split("\n")
    head, body = rows[:2], rows[2:]
    total = sum(tok.n(r) for r in body)
    n = max(1, round(total / target))
    size = total / n
    parts, cur, cur_t = [], [], 0
    for r in body:
        t = tok.n(r)
        if cur and cur_t + t > size * 1.15 and len(parts) < n - 1:
            parts.append("\n".join(head + cur)); cur, cur_t = [], 0
        cur.append(r); cur_t += t
    if cur:
        parts.append("\n".join(head + cur))
    return parts


def _split_long(text, tok, max_t):
    sents, parts, cur = re.split(r"(?<=[.;])\s+", text), [], ""
    for s in sents:
        if cur and tok.n(cur + " " + s) > max_t:
            parts.append(cur); cur = s
        else:
            cur = f"{cur} {s}".strip()
    if cur:
        parts.append(cur)
    return parts


def structure_chunks(us, tok, min_t, max_t, table_t):
    pieces = []          # (text, page, section, is_table, starts_section, standalone)
    heading = clause = ""
    for kind, text, page in us:
        if kind == "heading":
            heading, clause = _title(kind, text), ""
            pieces.append(("\n" + text, page, _section(heading, clause), False, True, False))
            continue
        if kind == "clause":
            clause = _title(kind, text)
        section = _section(heading, clause)
        if kind == "table" and tok.n(text) > table_t:
            # a big table is a lookup: row groups of <= table_t tokens, header repeated, one chunk each,
            # so a single row's meaning isn't averaged away inside an 800-token block of other rows
            pieces += [(p, page, section, True, False, True) for p in _split_table(text, tok, table_t)]
        elif tok.n(text) > max_t:
            pieces += [(p, page, section, False, False, False) for p in _split_long(text, tok, max_t)]
        else:
            pieces.append((text, page, section, kind == "table", kind == "clause", False))
    out, cur = [], []

    def flush():
        if cur:
            body = "\n\n".join(p[0].strip() for p in cur).strip()
            out.append(Chunk(body, cur[0][1], cur[-1][1], next((p[2] for p in cur if p[2]), ""),
                             any(p[3] for p in cur), tok.n(body)))
            cur.clear()

    for p in pieces:
        if p[5]:                                # standalone table piece: its own chunk
            flush(); cur.append(p); flush()
            continue
        size_now = tok.n("\n\n".join(x[0] for x in cur)) if cur else 0
        starts_section = p[4]
        if cur and (size_now + tok.n(p[0]) > max_t or (starts_section and size_now >= min_t)):
            flush()
        cur.append(p)
    flush()
    merged = []                                 # fold chunks under min_t into their neighbour when it fits
    for c in out:
        if merged and (c.n_tokens < min_t or merged[-1].n_tokens < min_t) and merged[-1].n_tokens + c.n_tokens <= max_t:
            m = merged[-1]
            m.text = m.text + "\n\n" + c.text
            m.page_end, m.has_table = c.page_end, m.has_table or c.has_table
            m.n_tokens = tok.n(m.text)
            m.section_title = m.section_title or c.section_title
        else:
            merged.append(c)
    return merged


def chunk_document(pages, strategy, cfg):
    tok = Tok(cfg["tokenizer"])
    us = units(pages)
    if strategy == "fixed":
        chunks = fixed_chunks(us, tok, cfg["fixed"]["size"], cfg["fixed"]["overlap"])
    else:
        chunks = structure_chunks(us, tok, cfg["structure"]["min_tokens"], cfg["structure"]["max_tokens"],
                                  cfg["structure"]["table_max_tokens"])
    chunks = [c for c in chunks if c.text.strip()]
    for i, c in enumerate(chunks):
        c.index = i
    return chunks
