"""Puts the project root on sys.path for the tests, and with REPORT_JSON=path writes every test's result,
duration and docstring to that file (the viva website's test table reads it)."""
import json
import os

_rows = []


def pytest_runtest_logreport(report):
    if report.when == "call" or (report.when == "setup" and report.outcome != "passed"):
        _rows.append({"id": report.nodeid, "outcome": report.outcome, "seconds": round(report.duration, 4)})


def pytest_collection_modifyitems(items):
    for item in items:
        doc = (getattr(item, "function", None).__doc__ or "").strip() if hasattr(item, "function") else ""
        item.user_properties.append(("doc", " ".join(doc.split())))


def pytest_sessionfinish(session):
    path = os.environ.get("REPORT_JSON")
    if not path:
        return
    docs = {item.nodeid: dict(item.user_properties).get("doc", "") for item in session.items}
    for r in _rows:
        r["doc"] = docs.get(r["id"], "")
    summary = {
        "total": len(_rows),
        "passed": sum(r["outcome"] == "passed" for r in _rows),
        "failed": sum(r["outcome"] == "failed" for r in _rows),
        "skipped": sum(r["outcome"] == "skipped" for r in _rows),
        "seconds": round(sum(r["seconds"] for r in _rows), 2),
    }
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"summary": summary, "tests": _rows}, f, ensure_ascii=False, indent=1)
