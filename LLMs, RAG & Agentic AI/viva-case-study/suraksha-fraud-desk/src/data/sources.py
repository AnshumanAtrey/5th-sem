"""Where each dataset lives and how to fetch it.

Mendeley's file host sits behind a Cloudflare check that plain curl/urllib fail (they get a "Just a moment..." HTML
page), so every download goes through curl_cffi with a Chrome TLS fingerprint."""
import io
import zipfile

from curl_cffi import requests

from config.settings import DATA_RAW

MENDELEY_DATASET = "f45bkkt8pr"          # Mishra & Soni (2022), "SMS Phishing Dataset for ML and Pattern Recognition"
MENDELEY_FILE = "Dataset_5971.zip"
SCAMSHIELD = "haxrits/ScamShield-IN"     # Hugging Face, Jun 2026, Indian SMS with fraud_type labels
HINGLISH = "bolewara/hinglish-scam-text-dataset"  # Hugging Face, Aug 2026, hand-written Hinglish scams

RAW_FILES = {
    "mendeley": DATA_RAW / "mendeley_sms_phishing.csv",
    "scamshield": DATA_RAW / "scamshield_in.parquet",
    "hinglish": DATA_RAW / "hinglish_scam_text.json",
}


def _get(url):
    r = requests.get(url, impersonate="chrome", timeout=120, allow_redirects=True)
    r.raise_for_status()
    return r


def mendeley_licence():
    meta = _get(f"https://data.mendeley.com/public-api/datasets/{MENDELEY_DATASET}").json()
    return (meta.get("data_licence") or {}).get("short_name") or (meta.get("data_licence") or {}).get("full_name")


def fetch_mendeley(out):
    files = _get(f"https://data.mendeley.com/public-api/datasets/{MENDELEY_DATASET}/files?folder_id=root&version=1").json()
    url = next(f["content_details"]["download_url"] for f in files if f["filename"] == MENDELEY_FILE)
    blob = _get(url).content
    if not blob.startswith(b"PK"):
        raise RuntimeError("Mendeley returned a non-zip body (Cloudflare challenge?): " + blob[:80].decode(errors="replace"))
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        csv_name = next(n for n in z.namelist() if n.lower().endswith(".csv"))
        out.write_bytes(z.read(csv_name))


def fetch_scamshield(out):
    urls = _get(f"https://huggingface.co/api/datasets/{SCAMSHIELD}/parquet/default/train").json()
    if len(urls) != 1:
        raise RuntimeError(f"expected one parquet shard for {SCAMSHIELD}, got {len(urls)}")
    out.write_bytes(_get(urls[0]).content)


def fetch_hinglish(out):
    out.write_bytes(_get(f"https://huggingface.co/datasets/{HINGLISH}/resolve/main/data.json").content)


FETCHERS = {"mendeley": fetch_mendeley, "scamshield": fetch_scamshield, "hinglish": fetch_hinglish}


def fetch_all(force=False):
    """Download whatever is missing. Returns {name: (path, size_bytes, downloaded_now)}."""
    DATA_RAW.mkdir(parents=True, exist_ok=True)
    report = {}
    for name, path in RAW_FILES.items():
        fresh = force or not path.exists()
        if fresh:
            FETCHERS[name](path)
        report[name] = (path, path.stat().st_size, fresh)
    return report
