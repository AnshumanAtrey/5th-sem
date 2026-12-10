"""Markdown -> styled HTML -> PDF (headless Edge). Used for the labelling guide and both reports.
usage: uv run --with markdown python md2pdf.py in.md [out.pdf] [--landscape] [--keep-html]"""
import subprocess, sys
from pathlib import Path
import markdown

CSS = """
@page { size: A4 %(orient)s; margin: 14mm 14mm 14mm 14mm; }
body { font-family: -apple-system, "Helvetica Neue", Arial, sans-serif; font-size: 9.6pt; line-height: 1.38;
       color: #1d2433; margin: 0; }
h1 { font-size: 16pt; margin: 0 0 6px; color: #13233f; }
h2 { font-size: 11.5pt; margin: 12px 0 4px; color: #13233f; border-bottom: 1px solid #d5dbe5; padding-bottom: 2px; }
h3 { font-size: 10.2pt; margin: 9px 0 3px; color: #13233f; }
p { margin: 3px 0 6px; } ul, ol { margin: 2px 0 6px 18px; padding: 0; } li { margin: 1px 0; }
table { border-collapse: collapse; width: 100%%; margin: 4px 0 8px; font-size: 8.6pt; page-break-inside: avoid; }
th, td { border: 1px solid #cfd6e1; padding: 3px 5px; vertical-align: top; text-align: left; }
th { background: #eef2f8; } tr:nth-child(even) td { background: #fafbfd; }
code { font-family: Menlo, Consolas, monospace; font-size: 8.4pt; background: #f1f3f7; padding: 0 2px; border-radius: 2px; }
pre { background: #f4f6fa; border: 1px solid #dde3ec; padding: 6px 8px; font-size: 8pt; line-height: 1.3;
      white-space: pre-wrap; page-break-inside: avoid; }
pre code { background: none; padding: 0; }
img { max-width: 100%%; page-break-inside: avoid; }
.figrow { display: flex; gap: 8px; align-items: flex-start; } .figrow img { flex: 1; min-width: 0; }
.caption { font-size: 8.2pt; color: #4a5568; margin: 0 0 8px; }
.pb { page-break-after: always; }
h1, h2, h3 { break-after: avoid; page-break-after: avoid; } p.caption { break-before: avoid; }
h2 + table, h3 + table, h2 + p, h3 + p { break-before: avoid; }
"""

def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    src = Path(args[0]).resolve()
    out = Path(args[1]).resolve() if len(args) > 1 else src.with_suffix(".pdf")
    orient = "landscape" if "--landscape" in sys.argv else "portrait"
    body = markdown.markdown(src.read_text(), extensions=["tables", "fenced_code", "sane_lists", "md_in_html"])
    html = src.with_suffix(".print.html")   # next to the .md so relative image paths resolve
    html.write_text(f"<!doctype html><html><head><meta charset='utf-8'><title>{src.stem}</title>"
                    f"<style>{CSS % {'orient': orient}}</style></head><body>{body}</body></html>")
    try:
        subprocess.run(["node", str(Path(__file__).with_name("print_pdf.mjs")), str(html), str(out), orient], check=True)
    finally:
        if "--keep-html" not in sys.argv:
            html.unlink(missing_ok=True)
    print("wrote", out)

if __name__ == "__main__":
    main()
