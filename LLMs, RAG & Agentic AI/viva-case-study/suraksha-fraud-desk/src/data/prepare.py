"""Turn the raw downloads into the three sets the experiment uses.

- train / test: older real SMS (Mendeley), mapped onto the case's three boxes, split 80/20.
- new_scam:    2026-style Indian scams the baseline never saw in training, the stand-in for the case's
               "new Hinglish KYC pending, click link scam". Plus a few normal Hinglish messages as a false-alarm check."""
import html
import json
import re

import pandas as pd
from sklearn.model_selection import train_test_split

from config.settings import DATA_PROCESSED, LABELS, SEED, TEST_SIZE
from src.data.sources import RAW_FILES

# Mendeley label -> the case's box. "ham" here is ordinary personal SMS (not bank alerts): stated in the README
MENDELEY_TO_CASE = {"smishing": "phishing", "ham": "legitimate", "spam": "promotional"}

# ScamShield-IN's "Generic Promo Fraud" rows are old-style "WINNER! cash prize" texts: not a new pattern, left out
OLD_STYLE_FRAUD = {"Generic Promo Fraud"}

# picks the hand-written Indian / Hinglish rows out of the Hinglish dataset (its English part is the old UCI corpus)
INDIAN_MARKERS = re.compile(
    r"₹|\bRs\.?\s?\d|\bINR\b|\bUPI\b|\bKYC\b|aadha+r|\bPAN\b|paytm|phonepe|gpay|\bSBI\b|HDFC|ICICI|\bRBI\b"
    r"|\blakh|\bcrore|\b(?:aapk[aeo]|karein|karo|chahiye|turant|abhi|ke liye|nahi|hai|hain|mein|bhej|mila)\b",
    re.IGNORECASE)

SETS = {name: DATA_PROCESSED / f"{name}.csv" for name in ("train", "test", "new_scam")}


def clean(text):
    text = html.unescape(str(text)).replace(" ", " ")
    return re.sub(r"\s+", " ", text).strip()


def norm(text):
    """Key for duplicate / leakage checks: lower case, words only."""
    return re.sub(r"\W+", " ", str(text).lower()).strip()


def load_mendeley():
    df = pd.read_csv(RAW_FILES["mendeley"], encoding_errors="replace")
    df = pd.DataFrame({"text": df["TEXT"].map(clean),
                       "label": df["LABEL"].str.strip().str.lower().map(MENDELEY_TO_CASE)})
    if df["label"].isna().any():
        raise ValueError(f"unmapped Mendeley labels: {df[df.label.isna()].index[:5].tolist()}")
    df = df[df["text"].str.len() > 0]
    df = df.loc[~df["text"].map(norm).duplicated()]
    return df.assign(source="mendeley_2022").reset_index(drop=True)


def split_old(df):
    train, test = train_test_split(df, test_size=TEST_SIZE, stratify=df["label"], random_state=SEED)
    out = []
    for name, part in (("train", train), ("test", test)):
        part = part.reset_index(drop=True)
        out.append(part.assign(id=[f"{name}-{i:04d}" for i in range(len(part))]))
    return out


def load_new_scams(seen):
    """seen = norm() keys of every Mendeley message, so nothing in this set was in training."""
    ss = pd.read_parquet(RAW_FILES["scamshield"])
    ss = ss[(ss["label"] == "fraud") & ~ss["fraud_type"].isin(OLD_STYLE_FRAUD)]
    scamshield = pd.DataFrame({"text": ss["message"].map(clean), "label": "phishing",
                               "source": "scamshield_in_2026", "fraud_type": ss["fraud_type"]})

    rows = json.loads(RAW_FILES["hinglish"].read_text())["rows"]
    hg = pd.DataFrame(rows)
    hg["text"] = hg["text"].map(clean)
    hg = hg[hg["text"].str.contains(INDIAN_MARKERS) & ~hg["text"].map(norm).isin(seen)]
    hinglish = pd.DataFrame({"text": hg["text"], "label": hg["label"].map({1: "phishing", 0: "legitimate"}),
                             "source": "bolewara_hinglish_2026", "fraud_type": None})

    new = pd.concat([scamshield, hinglish], ignore_index=True)
    new = new[~new["text"].map(norm).isin(seen)]
    new = new.loc[~new["text"].map(norm).duplicated()].reset_index(drop=True)
    return new.assign(id=[f"new-{i:04d}" for i in range(len(new))])


def build():
    old = load_mendeley()
    train, test = split_old(old)
    new = load_new_scams(set(old["text"].map(norm)))
    DATA_PROCESSED.mkdir(parents=True, exist_ok=True)
    cols = ["id", "text", "label", "source"]
    train[cols].to_csv(SETS["train"], index=False)
    test[cols].to_csv(SETS["test"], index=False)
    new[cols + ["fraud_type"]].to_csv(SETS["new_scam"], index=False)
    return summary({"train": train, "test": test, "new_scam": new})


def summary(sets):
    rows = []
    for name, df in sets.items():
        counts = df["label"].value_counts()
        rows.append({"set": name, "messages": len(df), **{lab: int(counts.get(lab, 0)) for lab in LABELS}})
    return pd.DataFrame(rows)


def load(name):
    return pd.read_csv(SETS[name], keep_default_na=False)
