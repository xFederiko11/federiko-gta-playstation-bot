"""Surface an official PS5 version for review from the monitor's local history.

No network, no draft creation, and no publication. A review key is stable across
runs. Mark coverage only after checking an actual draft or the public article.
"""
import json
import os
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

SONY = "https://www.playstation.com/it-it/support/hardware/ps5/system-software-info/"
VERSION = re.compile(r"[0-9]{2}\.[0-9]{2}-[0-9]{2}\.[0-9]{2}\.[0-9]{2}")
BASELINE = datetime(2026, 12, 6, 18, tzinfo=timezone.utc)
WINDOW = timedelta(hours=72)
COVERAGE = Path("data/ps5-editorial-coverage-v1.json")


def utc(value):
    dt = datetime.fromisoformat(value)
    if dt.tzinfo is None:
        raise ValueError("A timezone is required")
    return dt.astimezone(timezone.utc)


def select(history, coverage, now):
    if history["schema_version"] != 1 or not isinstance(history["records"], list):
        raise ValueError("Unrecognised history")
    if coverage["schema"] != "ps5-editorial-coverage-v1" or not isinstance(coverage["entries"], dict):
        raise ValueError("Unrecognised coverage")
    versions = {}
    for row in history["records"]:
        if not isinstance(row, dict):
            continue
        version = row.get("version")
        if not (isinstance(version, str) and VERSION.fullmatch(version) and
                row.get("game") == "PlayStation" and row.get("platform") == "PS5" and
                row.get("metric_kind") == "availability" and row.get("event_type") == "system_software_available" and
                row.get("source_url") == SONY and row.get("source_tier") == "primary" and
                row.get("verification") == "verified"):
            continue
        try:
            first, last = utc(row["first_observed_at"]), utc(row["last_observed_at"])
        except (ValueError, KeyError, TypeError):
            continue
        if not first <= last <= now:
            continue
        prior = versions.get(version, (first, last))
        versions[version] = (min(first, prior[0]), max(last, prior[1]))
    if not versions:
        return {"status": "no_verified_signal"}
    version, (first, last) = max(versions.items(), key=lambda item: (item[1][1], item[1][0], item[0]))
    key = f"sony-system:PS5:{version}"
    known = coverage["entries"].get(key)
    url = f'https://xfederiko11.github.io/gta-6/articoli/ps5-aggiornamento-{re.sub("[.-]", "-", version)}/'
    if isinstance(known, dict) and known.get("status") == "article_verified" and known.get("url") == url:
        return {"status": "article_verified", "key": key, "url": url}
    if isinstance(known, dict) and known.get("status") == "reviewed_draft" and isinstance(known.get("url"), str) and re.fullmatch(
            r"https://github\.com/xFederiko11/gta-6/pull/[1-9][0-9]*", known["url"]):
        return {"status": "reviewed_draft", "key": key, "url": known["url"]}
    if first < BASELINE or now - first > WINDOW:
        return {"status": "baseline_or_stale", "key": key}
    return {"status": "needs_editorial_review", "key": key, "version": version,
            "source": SONY, "first_observed_utc": first.isoformat(), "release_time": None,
            "action": "Check for an existing draft or article before writing. Do not send to X or Buffer."}


def main():
    try:
        report = select(json.loads(Path("history-public.json").read_text(encoding="utf-8")),
                        json.loads(COVERAGE.read_text(encoding="utf-8")), datetime.now(timezone.utc))
    except (OSError, ValueError, TypeError, KeyError):
        report = {"status": "input_unavailable"}
    print(json.dumps(report, ensure_ascii=False))
    if report["status"] == "needs_editorial_review" and (path := os.getenv("GITHUB_STEP_SUMMARY")):
        with open(path, "a", encoding="utf-8") as file:
            file.write(f"## PS5 / PS5 Pro {report['version']} · da verificare in redazione\n\n"
                       f"[Note Sony Italia]({SONY}) · prima osservazione {report['first_observed_utc']} "
                       f"(non è l’ora di rilascio) · `{report['key']}`\n\n"
                       "Prima di scrivere, controllare che non esista già una bozza o un articolo. "
                       "Nessun invio o accodamento.\n")


if __name__ == "__main__":
    main()
