"""Render captured terminal output as a terminal-style PNG (for demo/evidence screenshots).
usage: python term_shot.py out.png "title / command line" captured_output.txt [width]"""
import html, subprocess, sys
from pathlib import Path

out, title, src = Path(sys.argv[1]).resolve(), sys.argv[2], Path(sys.argv[3])
width = sys.argv[4] if len(sys.argv) > 4 else "1200"
body = html.escape(src.read_text())
page = out.with_suffix(".html")
page.write_text(f"""<!doctype html><html><head><meta charset=utf-8><style>
body{{margin:0;background:#f4f5f7;padding:18px;font-family:-apple-system,Arial,sans-serif}}
.win{{background:#16181d;border-radius:10px;overflow:hidden;box-shadow:0 2px 10px rgba(0,0,0,.18)}}
.bar{{background:#2a2d34;color:#c3c2b7;font-size:12.5px;padding:8px 12px}}
.dot{{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:6px;background:#5c5f66}}
pre{{margin:0;padding:14px 16px;color:#e6e6e3;font:12.5px/1.45 Menlo,Consolas,monospace;white-space:pre-wrap;word-break:break-word}}
</style></head><body><div class=win><div class=bar><span class=dot></span><span class=dot></span><span class=dot></span>
&nbsp;{html.escape(title)}</div><pre>{body}</pre></div></body></html>""")
try:
    subprocess.run(["node", str(Path(__file__).with_name("screenshot.mjs")), str(page), str(out), width], check=True)
finally:
    page.unlink(missing_ok=True)
print("wrote", out)
