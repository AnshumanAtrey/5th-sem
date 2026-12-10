"""Download the corpus listed in data/manifest.csv into data/pdfs/ (the PDFs are not shipped in the ZIP).
  python fetch_corpus.py            # skips files already present and verified

Uses the system curl with browser headers: rbidocs.rbi.org.in serves an HTML challenge page unless Accept /
Accept-Language are sent, egazette.gov.in has an incomplete certificate chain that Python's TLS check rejects,
and incometaxindia.gov.in fingerprints the TLS handshake (403 for curl too), so a refused download is retried
with curl_cffi impersonating Chrome. Every file is checked
against the sha256 recorded in the manifest, so a re-download is byte-identical or it fails loudly."""
import csv, hashlib, subprocess, sys, time
from settings import load_config

HEADERS = ["User-Agent: Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/537.36 (KHTML, like Gecko) "
           "Chrome/130.0 Safari/537.36",
           "Accept: text/html,application/xhtml+xml,application/xml;q=0.9,application/pdf,*/*;q=0.8",
           "Accept-Language: en-IN,en;q=0.9"]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    cfg = load_config()
    out = cfg["paths"]["pdf_dir"]
    out.mkdir(parents=True, exist_ok=True)
    bad = 0
    for row in csv.DictReader(open(cfg["paths"]["manifest"])):
        dest = out / f"{row['doc_id']}.pdf"
        if dest.exists() and sha(dest) == row.get("sha256"):
            continue
        cmd = ["curl", "-sSL", "--fail", "--retry", "3", "--max-time", "180", "-o", str(dest), row["url"]]
        for h in HEADERS:
            cmd[1:1] = ["-H", h]
        try:
            if subprocess.run(cmd).returncode != 0:          # refused: retry with a Chrome TLS fingerprint
                from curl_cffi import requests as cffi
                r = cffi.get(row["url"], impersonate="chrome", timeout=180)
                r.raise_for_status()
                dest.write_bytes(r.content)
            if not dest.read_bytes()[:5].startswith(b"%PDF"):
                raise ValueError("response is not a PDF")
            if row.get("sha256") and sha(dest) != row["sha256"]:
                raise ValueError("sha256 differs from the manifest (the publisher changed the file?)")
            print(f"ok   {row['doc_id']}")
        except Exception as e:
            bad += 1
            print(f"FAIL {row['doc_id']}: {e}  <- {row['url']}")
        time.sleep(1)
    print("all files present and verified" if not bad else f"{bad} file(s) failed")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
