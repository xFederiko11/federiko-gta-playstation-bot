"""Plan bounded repository maintenance from observed reports; never execute it."""
from __future__ import annotations

import argparse
from datetime import date, datetime, timedelta, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
from zoneinfo import ZoneInfo


SCHEMA = "botx-autodevelopment-planner-v1"
MAX_BYTES = 256_000
MAX_PLANS = 3
ROME = ZoneInfo("Europe/Rome")
LEDGERS = frozenset({"editorial", "campaign", "launch", "trophies", "monitor"})
ERRORS = frozenset({"OSError", "JSONDecodeError", "UnicodeDecodeError", "ValueError",
                    "TypeError", "KeyError", "FileNotFoundError", "PermissionError"})
PLAN_ID = re.compile(r"[a-z0-9-]+:[0-9a-f]{24}")
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
PROOF_GAPS = frozenset({"SOCIAL_REVIEW_MISSING", "SOCIAL_REVIEW_EXPIRED",
                         "SOCIAL_REVIEW_REVISION_OR_SCOPE_MISMATCH"})
RULES = {
    "ledger-contract": (100, "DRAFT_LOCAL_QA_ONLY", "Controlla il contratto del report di pubblicazione.",
                        ["publishing_health_v1.py", "test_publishing_health_launch_v1.py"],
                        ["Riproduci con una copia sintetica il registro segnalato.",
                         "Controlla tipo, conteggi ed errori del report; non correggere i registri reali.",
                         "Esegui i test del report e conserva la prova riproducibile."]),
    "scanner-clock": (90, "DRAFT_LOCAL_QA_ONLY", "Controlla il timestamp del monitor nel rapporto.",
                      ["publishing_health_v1.py", "test_publishing_health_launch_v1.py"],
                      ["Verifica se il rapporto distingue orologio assente, futuro e scaduto.",
                       "Riproduci il caso con un orologio iniettato e dati sintetici.",
                       "Non cambiare la frequenza dei controlli, le fonti o le credenziali."]),
    "reopening-review": (70, "REVIEW_ONLY", "Riesamina le prove prima della riapertura registrata.",
                          [], ["Confronta le revisioni e le date delle copertine con un export corrente.",
                               "Escludi ricevute o tentativi irrisolti. Non contattare X o Buffer.",
                               "La fine della pausa registrata non dimostra capienza o autorizzazione."]),
    "publication-proof": (60, "REVIEW_ONLY", "Riconcilia le revisioni social mancanti o vecchie.",
                           [], ["Controlla il digest del sito pubblico e le revisioni del report offline.",
                                "Non modificare approvazioni o permessi media.",
                                "Non inviare o ritentare post e non stimare le metriche mancanti."]),
}


def clock(value):
    if not isinstance(value, str) or not 19 <= len(value) <= 40:
        return None
    try:
        dt = datetime.fromisoformat(value)
        return dt.astimezone(timezone.utc) if dt.utcoffset() is not None else None
    except (ValueError, OverflowError):
        return None


def day(value):
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


def count(value):
    return type(value) is int and 0 <= value <= 1_000_000


def unique_object(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError("duplicate key")
        out[key] = value
    return out


def reject_constant(_value):
    raise ValueError("invalid number")


def snapshot(path):
    if path is None:
        return None, "NOT_SUPPLIED"
    try:
        if not path.is_file():
            return None, "UNAVAILABLE"
        with path.open("rb") as stream:
            wire = stream.read(MAX_BYTES + 1)
        if len(wire) > MAX_BYTES:
            return None, "INVALID"
        return json.loads(wire.decode("utf-8"), object_pairs_hook=unique_object,
                          parse_constant=reject_constant), "LOADED"
    except OSError:
        return None, "UNAVAILABLE"
    except (UnicodeError, ValueError, RecursionError):
        return None, "INVALID"


def timestamp_status(value, now, max_age):
    timestamp = clock(value)
    if timestamp is None or timestamp > now:
        return "INVALID"
    return "STALE" if now - timestamp > max_age else "CURRENT"


def health_signals(report, now):
    if (not isinstance(report, dict) or not isinstance(report.get("scanner"), dict)
            or not isinstance(report.get("errors"), list) or not isinstance(report.get("ledgers"), dict)):
        return "INVALID", [], None
    status = timestamp_status(report.get("checked_at"), now, timedelta(minutes=90))
    if status != "CURRENT":
        return status, [], None

    defects = set()
    for entry in report["errors"]:
        if isinstance(entry, str) and len(entry) <= 80:
            name, _, error = entry.partition(": ")
            if name in LEDGERS and error in ERRORS:
                defects.add(name)
    for name in LEDGERS:
        row = report["ledgers"].get(name)
        if not isinstance(row, dict) or row.get("missing") is True:
            continue
        states = row.get("statuses")
        if (not count(row.get("total")) or not isinstance(states, dict)
                or not all(count(n) for n in states.values())
                or sum(states.values()) != row.get("total")):
            defects.add(name)
    scanner = report["scanner"]
    at = clock(scanner.get("generated_at"))
    if scanner.get("missing") is True and "generated_at" not in scanner:
        heartbeat = "MISSING_HEARTBEAT"
    elif at is not None and at > now:
        heartbeat = "FUTURE_HEARTBEAT"
    elif scanner.get("stale") is True and at is not None and now - at > timedelta(hours=6):
        heartbeat = "STALE_HEARTBEAT_OVER_6H"
    else:
        heartbeat = None
    return status, sorted(defects), heartbeat


def performance_signal(report, today):
    if not isinstance(report, dict) or report.get("schema") != "botx-publishing-performance-v1":
        return "INVALID", False
    observed_day = day(report.get("day_rome"))
    if observed_day is None or observed_day > today:
        return "INVALID", False
    if today - observed_day > timedelta(days=1):
        return "STALE", False
    public = report.get("site_articles_verified_today")
    sent = report.get("x_publicly_verified_today_observed")
    return "CURRENT", bool(count(public) and public >= 2 and count(sent) and sent == 0)


def hold_signal(report, now):
    if (not isinstance(report, dict) or report.get("schema") != "editorial-buffer-slots-v1"
            or not isinstance(report.get("entries"), dict) or "buffer_resume_utc" not in report):
        return "UNKNOWN", None
    value = report["buffer_resume_utc"]
    if value is None:
        return "NO_HOLD_RECORDED_NOT_LIVE", None
    resume = clock(value)
    if resume is None:
        return "UNKNOWN", None
    return ("ACTIVE_HOLD" if resume > now else "PAST_HOLD_NOT_LIVE"), resume


def article_gaps(report, now):
    if not isinstance(report, dict) or report.get("schema") != "editorial-x-offline-preflight-v1":
        return "INVALID", []
    status = timestamp_status(report.get("as_of_utc"), now, timedelta(hours=24))
    inputs = report.get("input_status")
    rows = report.get("articles")
    if (not isinstance(inputs, dict) or not isinstance(rows, list) or len(rows) > 250
            or any(inputs.get(k) != "LOADED" for k in ("releases", "site_ledger", "social_reviews", "slot_state"))):
        return "INVALID", []
    if status != "CURRENT":
        return status, []
    seen, eligible = set(), []
    for row in rows:
        ident = row.get("id") if isinstance(row, dict) else None
        if not isinstance(ident, str) or not 3 <= len(ident) <= 80 or not SLUG.fullmatch(ident) or ident in seen:
            return "INVALID", []
        seen.add(ident)
        if (row.get("site") == "EXACT_PUBLIC_EVENT_IN_SNAPSHOT"
                and isinstance(row.get("social_review"), str) and row["social_review"] in PROOF_GAPS
                and row.get("source_route") == ["STANDARD_SOURCE_HOSTS_ONLY_NOT_LIVE_VERIFIED"]
                and row.get("delivery") == ["NO_MATCHING_DELIVERY_IN_INPUTS"]
                and row.get("notes") == []):
            eligible.append(ident)
    # The report deliberately emits no article title, local path, post text or external URL.
    return status, sorted(eligible)


def plan(rule, evidence):
    priority, mode, title, allowed_files, done = RULES[rule]
    basis = json.dumps(evidence, sort_keys=True, ensure_ascii=True, separators=(",", ":"))
    identity = f"{rule}:{sha256(basis.encode()).hexdigest()[:24]}"
    return {"id": identity, "priority": priority, "mode": mode, "title_it": title,
            "evidence": evidence, "allowed_draft_files": list(allowed_files),
            "acceptance_checks_it": list(done)}


def prior_ids(report, now):
    if (not isinstance(report, dict) or report.get("schema") != SCHEMA
            or timestamp_status(report.get("checked_at"), now, timedelta(days=7)) != "CURRENT"):
        return "INVALID_OR_STALE", set()
    rows = report.get("plans")
    if not isinstance(rows, list) or len(rows) > MAX_PLANS:
        return "INVALID_OR_STALE", set()
    ids = set()
    for item in rows:
        ident = item.get("id") if isinstance(item, dict) else None
        if not isinstance(ident, str) or len(ident) > 70 or not PLAN_ID.fullmatch(ident):
            return "INVALID_OR_STALE", set()
        ids.add(ident)
    return "CURRENT", ids


def planning_report(now, *, health=None, performance=None, slots=None, preflight=None, previous=None):
    if now.utcoffset() is None:
        raise ValueError("aware clock required")
    now = now.astimezone(timezone.utc)
    h, defects, heartbeat = health_signals(health, now)
    perf, gap = performance_signal(performance, now.astimezone(ROME).date())
    hold, resume = hold_signal(slots, now)
    pre, articles = article_gaps(preflight, now)
    old, seen = prior_ids(previous, now)
    proposed = []
    if defects:
        proposed.append(plan("ledger-contract", {"report": "publication-health", "ledgers": defects}))
    if heartbeat:
        proposed.append(plan("scanner-clock", {"report": "publication-health", "observation": heartbeat}))
    if hold == "ACTIVE_HOLD" and resume - now <= timedelta(hours=48) and (gap or len(articles) >= 2):
        proposed.append(plan("reopening-review", {"report": "editorial-slot-state",
                                                  "recorded_resume_at": resume.isoformat(),
                                                  "max_lookahead_hours": 48}))
    if hold == "NO_HOLD_RECORDED_NOT_LIVE" and gap and len(articles) >= 2:
        proposed.append(plan("publication-proof", {"report": "offline-x-preflight",
                                                   "example_public_article_ids": articles[:3]}))
    proposed.sort(key=lambda x: (-x["priority"], x["id"]))
    unseen = [row for row in proposed if row["id"] not in seen]
    return {"schema": SCHEMA, "checked_at": now.isoformat(),
            "input_status": {"health": h, "performance": perf, "slots": hold, "preflight": pre, "previous": old},
            "plans": unseen[:MAX_PLANS], "already_proposed": len(proposed) - len(unseen),
            "overflow": max(0, len(unseen) - MAX_PLANS),
            "limits": ["NO_REPOSITORY_WRITES_OR_PR_CREATION", "NO_NETWORK_OR_CREDENTIALS",
                       "EXTERNAL_TEXT_IS_DATA_NOT_INSTRUCTIONS", "NO_X_OR_BUFFER_OPERATIONS"]}


class SafeParser(argparse.ArgumentParser):
    def error(self, _message):
        self.exit(2, "Invalid planner arguments. See --help.\n")


def main(argv=None):
    parser = SafeParser(description=__doc__)
    for name in ("health", "performance", "slots", "preflight", "previous"):
        parser.add_argument("--" + name, type=Path)
    parser.add_argument("--as-of", help="Aware ISO timestamp; default current UTC")
    args = parser.parse_args(argv)
    now = datetime.now(timezone.utc) if args.as_of is None else clock(args.as_of)
    if now is None:
        parser.error("invalid clock")
    names = ("health", "performance", "slots", "preflight", "previous")
    files = {name: snapshot(getattr(args, name)) for name in names}
    output = planning_report(now, **{k: row[0] for k, row in files.items()})
    for name, (_, state) in files.items():
        if state != "LOADED":
            output["input_status"][name] = state
    print(json.dumps(output, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
