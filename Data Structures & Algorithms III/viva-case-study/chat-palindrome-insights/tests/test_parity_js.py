"""The website's JavaScript copy (web/src/lib/palindrome.js) gives exactly the Python answers."""
import json
import random
import shutil
import subprocess
from pathlib import Path

import pytest

from palindrome import analyse

JS = Path(__file__).resolve().parent.parent / "web" / "src" / "lib" / "palindrome.js"
RUNNER = (
    f"import {{ analyse }} from {json.dumps(JS.as_uri())};"
    "let s = ''; process.stdin.on('data', (d) => (s += d));"
    "process.stdin.on('end', () => console.log(JSON.stringify(JSON.parse(s).map(([t, r]) => analyse(t, r)))));"
)


@pytest.mark.skipif(shutil.which("node") is None or not JS.exists(), reason="needs Node and web/src/lib/palindrome.js")
def test_js_matches_python():
    """2,000 messages (sample chat, Hindi, emoji, accents, random) x 2 rules: JS and Python agree on every field."""
    rng = random.Random(2026)
    pool = list("aAbBcC ,.!?'0123") + ["😂", "🏎️", "म", "ल", "य", "ा", "é", "é", "ß"]
    texts = [line for line in (JS.parent.parent.parent.parent / "data" / "sample_chat.txt").read_text(encoding="utf-8").splitlines()]
    texts += ["", "Was it a car or a cat I saw?", "मलयालम", "Été", "!!! 😂"]
    while len(texts) < 2000:
        texts.append("".join(rng.choice(pool) for _ in range(rng.randint(0, 40))))
    cases = [(t, rule) for t in texts for rule in ("letters", "exact")]
    out = subprocess.run(["node", "--input-type=module", "-e", RUNNER], input=json.dumps(cases),
                         capture_output=True, text=True, check=True).stdout
    js = json.loads(out)
    for (text, rule), got in zip(cases, js):
        assert got == analyse(text, rule), (text, rule)
