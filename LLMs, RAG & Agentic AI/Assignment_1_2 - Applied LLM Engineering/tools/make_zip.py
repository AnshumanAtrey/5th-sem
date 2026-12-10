"""Build <RollNo>_<Name>_Submission.zip in the brief's layout and check it from a clean extract.
  python tools/make_zip.py            (run from the assignment folder)
Leaves out what must never ship: .env (keys), the Qdrant index (rebuilt by ingest.py), the corpus PDFs
(listed with URLs + sha256 in manifest.csv, fetch_corpus.py re-downloads them), caches and temp files."""
import sys, tempfile, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NAME = "150096724029_AnshumanAtrey_Submission"
SKIP_DIRS = {"__pycache__", ".pytest_cache", "index", "pdfs", ".venv", "node_modules"}
SKIP_FILES = {".env", ".DS_Store"}
REQUIRED = [
    "CS1_ClaimFast/report_CS1.pdf", "CS1_ClaimFast/prompts/zero_shot.txt", "CS1_ClaimFast/prompts/few_shot_k3.txt",
    "CS1_ClaimFast/prompts/few_shot_k5.txt", "CS1_ClaimFast/prompts/few_shot_k8.txt", "CS1_ClaimFast/prompts/cot.txt",
    "CS1_ClaimFast/data/dev.jsonl", "CS1_ClaimFast/data/test.jsonl", "CS1_ClaimFast/data/labelling_guide.pdf",
    "CS1_ClaimFast/outputs/results.csv", "CS1_ClaimFast/code/README.md", "CS1_ClaimFast/code/requirements.txt",
    "CS1_ClaimFast/error_analysis.xlsx",
    "CS2_PolicyLens/report_CS2.pdf", "CS2_PolicyLens/src/ingest.py", "CS2_PolicyLens/src/search.py",
    "CS2_PolicyLens/src/config.yaml", "CS2_PolicyLens/src/requirements.txt", "CS2_PolicyLens/data/manifest.csv",
    "CS2_PolicyLens/eval/questions.csv", "CS2_PolicyLens/eval/metrics.csv", "CS2_PolicyLens/eval/retrieval_log.csv",
    "CS2_PolicyLens/logs/run1.log", "CS2_PolicyLens/logs/run2_rerun.log", "CS2_PolicyLens/README.md",
]


def wanted(path):
    rel = path.relative_to(ROOT)
    return (path.is_file() and not (set(rel.parts) & SKIP_DIRS) and path.name not in SKIP_FILES
            and not path.name.endswith(".print.html"))


def main():
    missing = [r for r in REQUIRED if not (ROOT / r).exists()]
    if missing:
        sys.exit("not ready, missing:\n  " + "\n  ".join(missing))
    files = sorted(p for top in ("CS1_ClaimFast", "CS2_PolicyLens") for p in (ROOT / top).rglob("*") if wanted(p))
    files += [ROOT / "README.md", ROOT / ".env.example", ROOT / "question.pdf"]
    out = ROOT / "submission" / f"{NAME}.zip"
    out.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for f in files:
            z.write(f, Path(NAME) / f.relative_to(ROOT))
    with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(out) as z:   # check from a clean extract
        z.extractall(tmp)
        got = {str(p.relative_to(Path(tmp) / NAME)) for p in Path(tmp, NAME).rglob("*") if p.is_file()}
        leaks = [g for g in got if g.endswith(".env") or "/index/" in g or g.startswith("CS2_PolicyLens/data/pdfs")]
        lost = [r for r in REQUIRED if r not in got]
    print(f"{out.name}: {len(files)} files, {out.stat().st_size / 1e6:.1f} MB | missing after extract: {lost or 'none'} | "
          f"leaks: {leaks or 'none'}")


if __name__ == "__main__":
    main()
