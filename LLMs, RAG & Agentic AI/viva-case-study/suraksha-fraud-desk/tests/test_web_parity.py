"""The website recomputes the baseline's scores and the cascade in JavaScript. This runs its parity test, which
checks those numbers against sklearn and the Python cascade sweep (web/tests/parity.test.mjs)."""
import shutil
import subprocess

import pytest

from config.settings import ROOT


@pytest.mark.skipif(shutil.which("node") is None, reason="Node.js is not installed")
def test_web_matches_python():
    if not (ROOT / "web" / "public" / "data" / "messages.json").exists():
        pytest.skip("web data not exported yet: run python3.12 -m pipeline.step9_web_data")
    out = subprocess.run(["node", str(ROOT / "web" / "tests" / "parity.test.mjs")], capture_output=True, text=True)
    assert out.returncode == 0, out.stdout + out.stderr
