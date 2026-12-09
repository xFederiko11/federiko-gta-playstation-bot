"""Offline-only audit of a saved site → X snapshot; never a publication permission.

Example (redirect stdout only to a separate diagnostic file if needed):
    python editorial_x_preflight_v1.py --releases RELEASES_JSON --site-ledger EVENTS_JSON \
        --social-reviews daily-article-social-review-v1.json \
        --slot-state .state/editorial-buffer-slots-v1.json \
        --history .state/editorial-autopilot-v137.json \
        --x-permalinks data/x-permalinks-v1.json --as-of 2026-12-16T10:00:00Z

Inputs are preexisting local snapshots. No endpoints, console credentials, state
writes, approvals or publishable content. Review/hold projections are dated
estimates from those files; separate live checks would still be needed.
"""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import date, datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo


ROME = ZoneInfo("Europe/Rome")
BASE = "https://xfederiko11.github.io/gta-6/articoli/"
ID = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
X_POST = re.compile(r"https://(?:www\.)?(?:x\.com|twitter\.com)/xfederiko11/status/[0-9]+/?", re.I)
MAX_INPUT_BYTES = 5_000_000
# Mirrors only the offline host/URL provision of editorial_buffer_slots_v1.approved.
# Do not import that module: importing it would also import the Buffer client.
STANDARD_HOSTS = frozenset({
    "www.playstation.com", "www.rockstargames.com", "support.rockstargames.com",
    "www.powerpyx.com", "www.gtabase.com", "www.pcgamer.com", "gtaseries.com",
    "www.ign.com", "insider-gaming.com",
})
XBOX_WIRE_PROOFS = frozenset({
    "https://news.xbox.com/en-us/2026/11/23/grand-theft-auto-vi-xbox-cloud-and-remote-play/",
    "https://news.xbox.com/en-us/2026/11/10/grand-theft-auto-6-comes-to-xbox-cloud-gaming-november-19/",
})
PERMALINK_PROOF = "Buffer sent Post.externalLink on verified @xFederiko11 channel"
MISSING = "UNAVAILABLE_OR_INVALID"


def aware(value):
    """Use UTC internally; minute/hour windows and comparisons require a timezone."""
    if not isinstance(value, str):
        raise ValueError("timezone required")
    parsed = datetime.fromisoformat(value)
    if parsed.utcoffset() is None:
        raise ValueError("timezone required")
    return parsed.astimezone(timezone.utc)


def datestr(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("invalid review date")
    return date.fromisoformat(value)


def at_or_before(value, as_of):
    try:
        return aware(value) <= as_of
    except (TypeError, ValueError):
        return False


def safe_id(value):
    return isinstance(value, str) and len(value) <= 120 and ID.fullmatch(value) is not None


def article_url(ident):
    return BASE + ident + "/"


def digest(row):
    # Existing site-publisher and owned-article consumer contract.
    return sha256(json.dumps(row, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def strict_mapping(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate key")
        result[key] = value
    return result


def invalid_constant(_value):
    raise ValueError("invalid JSON value")


def read_snapshot(path):
    if path is None:
        return None
    try:
        with path.open("rb") as stream:
            raw = stream.read(MAX_INPUT_BYTES + 1)
        if len(raw) > MAX_INPUT_BYTES:
            return None
        return json.loads(raw.decode("utf-8"), object_pairs_hook=strict_mapping,
                          parse_constant=invalid_constant)
    except (OSError, UnicodeError, ValueError, RecursionError):
        return None


def object_items(value):
    return isinstance(value, dict) and all(isinstance(item, dict) for item in value.values())


def record_list(value):
    return isinstance(value, list) and all(isinstance(item, dict) for item in value)


def indexed(records):
    if not record_list(records):
        return None
    out = {}
    for row in records:
        ident = row.get("id")
        if not safe_id(ident) or ident in out:
            return None
        out[ident] = row
    return out


def site_input(doc):
    if (not isinstance(doc, dict) or doc.get("schema") != "botx-publication-events-v1"
            or not object_items(doc.get("events"))):
        return None
    base = doc.get("baseline_release_ids", [])
    return doc if isinstance(base, list) and all(safe_id(x) for x in base) else None


def review_input(doc):
    if not isinstance(doc, dict) or doc.get("schema") != "daily-article-social-review-v1":
        return None
    return indexed(doc.get("items"))


def slot_input(doc):
    if (not isinstance(doc, dict) or doc.get("schema") != "editorial-buffer-slots-v1"
            or not object_items(doc.get("entries")) or not object_items(doc.get("pending", {}))):
        return None
    return doc


def history_input(doc):
    if not isinstance(doc, dict):
        return None
    fields = [field for field in ("entries", "posts") if field in doc]
    if len(fields) != 1 or not object_items(doc[fields[0]]):
        return None
    return list(doc[fields[0]].values())


def permalinks_input(doc):
    if (not isinstance(doc, dict) or doc.get("schema") != "verified-buffer-x-permalinks-v1"
            or not record_list(doc.get("posts"))):
        return None
    return doc["posts"]


def hold_at(slot, as_of):
    if slot is None:
        return "BUFFER_HOLD_UNKNOWN", None
    if slot.get("buffer_resume_utc") is None:
        return "NO_RATE_LIMIT_HOLD_IN_SNAPSHOT", None
    try:
        until = aware(slot["buffer_resume_utc"])
    except (ValueError, TypeError):
        return "BUFFER_HOLD_UNKNOWN", None
    return ("BUFFER_RATE_LIMIT_HOLD" if until > as_of else "RECORDED_HOLD_ELAPSED"), until


def cover_of(row):
    cover = (row or {}).get("cover")
    if cover is None:
        return None, None
    if not isinstance(cover, dict) or not isinstance(cover.get("sha256"), str) or not re.fullmatch(
            r"[0-9a-f]{64}", cover["sha256"]):
        raise ValueError("invalid cover")
    return cover, cover["sha256"]


def site_proof(ident, row, ledger, as_of):
    if ledger is None:
        return "PUBLIC_LEDGER_UNAVAILABLE"
    if row is None:
        return "DAILY_RELEASE_MISSING"
    try:
        _, cover_sha = cover_of(row)
    except ValueError:
        return "DAILY_COVER_METADATA_INVALID"
    expected = digest(row)
    if any(entry.get("id") == ident and entry.get("state") == "PUBLISHED_SITE"
           and entry.get("url") == article_url(ident) and entry.get("revision") == expected
           and "cover_sha256" in entry and entry["cover_sha256"] == cover_sha
           and at_or_before(entry.get("first_verified_at"), as_of)
           for entry in ledger["events"].values()):
        return "EXACT_PUBLIC_EVENT_IN_SNAPSHOT"
    if ident in ledger.get("baseline_release_ids", []):
        return "BASELINE_WITHOUT_EXACT_PUBLIC_EVENT"
    return "EXACT_PUBLIC_EVENT_MISSING"


def cover_review(row, day):
    if row is None:
        return "NO_DAILY_RELEASE_TO_COMPARE"
    try:
        cover, _ = cover_of(row)
        if cover is None:
            return "TEXT_ONLY_NO_COVER_REVIEW"
        if cover.get("kind") not in ("original_illustration", "approved_gameplay"):
            return "COVER_KIND_OUTSIDE_STANDARD_ROUTE"
        return ("SITE_COVER_REVIEW_EXPIRED" if day > datestr(cover.get("review_by"))
                else "SITE_COVER_REVIEW_DATE_CURRENT_NOT_X_RIGHTS")
    except ValueError:
        return "SITE_COVER_REVIEW_METADATA_INVALID"


def social_review(ident, row, registry, day):
    if registry is None:
        return "SOCIAL_REVIEW_REGISTRY_UNAVAILABLE"
    review = registry.get(ident)
    if review is None:
        return "SOCIAL_REVIEW_MISSING"
    if review.get("publication_type") == "substantial_update":
        return "SUBSTANTIAL_UPDATE_OUTSIDE_STANDARD_AUDIT"
    if row is None:
        return "NO_DAILY_RELEASE_TO_COMPARE"
    try:
        start, end = datestr(review.get("reviewed_on")), datestr(review.get("valid_through"))
        if end < start:
            return "SOCIAL_REVIEW_DATES_INVALID"
    except ValueError:
        return "SOCIAL_REVIEW_DATES_INVALID"
    if day > end:
        return "SOCIAL_REVIEW_EXPIRED"
    if day < start:
        return "SOCIAL_REVIEW_NOT_YET_CURRENT"
    try:
        _, cover_sha = cover_of(row)
    except ValueError:
        return "DAILY_COVER_METADATA_INVALID"
    original = {key: value for key, value in row.items() if key not in {"published", "release_slot"}}
    if (review.get("channels") != ["site", "x"] or "cover_sha256" not in review
            or review["cover_sha256"] != cover_sha or review.get("article_sha256") != digest(original)):
        return "SOCIAL_REVIEW_REVISION_OR_SCOPE_MISMATCH"
    return "SOCIAL_REVIEW_MATCHES_LIVE_CHECKS_NOT_RUN"


def source_route(row):
    if row is None:
        return ["DAILY_RELEASE_MISSING"]
    sources = row.get("sources")
    if not record_list(sources) or not sources:
        return ["SOURCES_UNAVAILABLE_OR_INVALID"]
    codes = set()
    for source in sources:
        url = source.get("url")
        try:
            if not isinstance(url, str):
                raise ValueError("invalid source")
            parsed = urlsplit(url)
            if (parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password
                    or parsed.port not in (None, 443) or re.search(r"\s", url)):
                raise ValueError("invalid source")
            if url in XBOX_WIRE_PROOFS or parsed.hostname in STANDARD_HOSTS:
                continue
            hostname = parsed.hostname.removeprefix("www.").removeprefix("m.")
            if hostname in {"youtube.com", "youtu.be", "youtube-nocookie.com"}:
                codes.add("COMMUNITY_YOUTUBE_UNSUPPORTED" if row.get("status", "").casefold() == "community"
                          else "YOUTUBE_SOURCE_UNSUPPORTED")
            else:
                codes.add("SOURCE_OUTSIDE_STANDARD_ALLOWLIST")
        except (AttributeError, ValueError):
            codes.add("SOURCE_URL_INVALID")
    return sorted(codes) or ["STANDARD_SOURCE_HOSTS_ONLY_NOT_LIVE_VERIFIED"]


def owned_x_link(value):
    return isinstance(value, str) and X_POST.fullmatch(value) is not None


def observed_delivery(entry, as_of):
    receipt = entry.get("receipt")
    receipt = receipt if isinstance(receipt, dict) else {}
    sent = (entry.get("status") == "sent" and bool(entry.get("buffer_id"))
            and ((receipt.get("outcome") == "sent_receipt"
                  and receipt.get("buffer_id", entry["buffer_id"]) == entry["buffer_id"]
                  and at_or_before(receipt.get("sent_at") or entry.get("sent_at"), as_of))
                 or (entry.get("buffer_receipt_verified") is True
                     and at_or_before(entry.get("sent_at") or entry.get("completed_utc"), as_of))))
    if sent and entry.get("public_x_independently_checked") is True and owned_x_link(entry.get("permalink")):
        return "PUBLIC_X_VERIFIED_IN_SNAPSHOT"
    if sent:
        return "BUFFER_SENT_RECEIPT_IN_SNAPSHOT"
    if (entry.get("status") == "scheduled" and entry.get("buffer_status") == "scheduled"
            and bool(entry.get("buffer_id")) and at_or_before(entry.get("queue_confirmed_utc"), as_of)):
        return "SCHEDULED_IN_SNAPSHOT_NOT_LIVE"
    if entry.get("status") == "rejected":
        return "REJECTED_RECORD_DO_NOT_RETRY"
    return "UNCERTAIN_OR_ATTEMPTED_RECORD_DO_NOT_RETRY"


def delivery(ident, slot, histories, links, as_of):
    url = article_url(ident)
    own = [] if slot is None else [entry for entry in slot["entries"].values() if entry.get("url") == url]
    historical = [entry for entry in histories if entry.get("url") == url]
    statuses = {observed_delivery(entry, as_of) for entry in own + historical}
    if (slot is not None and ident in slot["entries"]
            and slot["entries"][ident].get("url") != url):
        statuses.add("SLOT_KEY_CLAIMED_WITHOUT_MATCHING_URL_DO_NOT_RETRY")
    if any(p.get("article_url") == url and p.get("verified_by") == PERMALINK_PROOF
           and owned_x_link(p.get("x_url")) and at_or_before(p.get("sent_at"), as_of) for p in (links or [])):
        statuses.add("BUFFER_SENT_PERMALINK_IN_SNAPSHOT_NOT_INDEPENDENT_X_CHECK")
    if not statuses:
        statuses.add("DELIVERY_SLOT_STATE_UNAVAILABLE" if slot is None else "NO_MATCHING_DELIVERY_IN_INPUTS")
    return sorted(statuses)


def related_notes(ident, row, slot, histories):
    if slot is None:
        return []
    notes = []
    if slot.get("pending", {}).get(ident, {}).get("reason") == "evergreen_unresolved_delivery":
        notes.append("PREVIOUS_EVERGREEN_UNRESOLVED_RECORDED")
    try:
        _, sha = cover_of(row)
    except ValueError:
        return notes
    if sha is not None and (any(entry.get("cover_sha256") == sha and key != ident
                                and entry.get("url") != article_url(ident)
                                for key, entry in slot["entries"].items())
                            or any(entry.get("cover_sha256") == sha and entry.get("url") != article_url(ident)
                                   for entry in histories)):
        notes.append("SAME_COVER_CLAIMED_BY_OTHER_RECORD_IN_INPUTS")
    return notes


def count_values(rows, field):
    return dict(sorted(Counter(row[field] for row in rows).items()))


def audit(as_of, *, releases, site_ledger, social_reviews, slot_state, histories=(), x_permalinks=None):
    if as_of.utcoffset() is None:
        raise ValueError("timezone required")
    as_of = as_of.astimezone(timezone.utc)
    daily = indexed(releases)
    ledger = site_input(site_ledger)
    reviews = review_input(social_reviews)
    slot = slot_input(slot_state)
    historic = [history_input(doc) for doc in histories]
    history_rows = [entry for history in historic if history is not None for entry in history]
    links = permalinks_input(x_permalinks)
    hold, resume = hold_at(slot, as_of)
    day = as_of.astimezone(ROME).date()
    at_resume = resume.astimezone(ROME).date() if resume is not None and resume > as_of else None
    rows = []
    for ident in sorted((daily or {}).keys() | (reviews or {}).keys()):
        release = (daily or {}).get(ident)
        row = {
            "id": ident,
            "site": site_proof(ident, release, ledger, as_of),
            "social_review": social_review(ident, release, reviews, day),
            "cover_review": cover_review(release, day),
            "source_route": source_route(release),
            "delivery": delivery(ident, slot, history_rows, links, as_of),
            "notes": related_notes(ident, release, slot, history_rows),
        }
        if daily is None:
            row["notes"].append("DAILY_RELEASE_LIST_UNAVAILABLE")
        if at_resume is not None:
            row["social_review_at_recorded_resume"] = social_review(ident, release, reviews, at_resume)
            row["cover_review_at_recorded_resume"] = cover_review(release, at_resume)
        rows.append(row)
    return {
        "schema": "editorial-x-offline-preflight-v1",
        "as_of_utc": as_of.isoformat(), "day_rome": day.isoformat(),
        "buffer_hold": {"status": hold, "resume_utc": resume.isoformat() if resume else None},
        "input_status": {
            "releases": "LOADED" if daily is not None else MISSING,
            "site_ledger": "LOADED" if ledger is not None else MISSING,
            "social_reviews": "LOADED" if reviews is not None else MISSING,
            "slot_state": "LOADED" if slot is not None else MISSING,
            "history_snapshots_loaded": sum(x is not None for x in historic),
            "history_snapshots_unavailable": sum(x is None for x in historic),
            "x_permalink_snapshot": "LOADED" if links is not None else MISSING,
        },
        "limits": [
            "NO_LIVE_QUEUE_ACCOUNT_OR_PERMALINK_CHECK", "MANUAL_POSTS_MAY_NOT_BE_IN_INPUTS",
            "NO_CADENCE_SOURCE_PASSAGE_MEDIA_BYTES_OR_QUOTA_CHECK", "NO_APPROVAL_OR_SEND_AUTHORIZATION",
            "SITE_COVER_REVIEW_DATE_IS_NOT_AN_X_RIGHTS_GRANT",
        ],
        "counts": {field: count_values(rows, field) for field in ("site", "social_review", "cover_review")},
        "articles": rows,
    }


class RedactedParser(argparse.ArgumentParser):
    def error(self, _message):
        self.exit(2, "Invalid offline preflight arguments. See --help.\n")


def main(argv=None):
    parser = RedactedParser(description=__doc__.splitlines()[0])
    for name in ("releases", "site-ledger", "social-reviews", "slot-state"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--history", type=Path, action="append", default=[],
                        help="additional explicit bot delivery snapshot (may repeat)")
    parser.add_argument("--x-permalinks", type=Path)
    parser.add_argument("--as-of", help="aware ISO timestamp; default current UTC")
    args = parser.parse_args(argv)
    try:
        as_of = aware(args.as_of) if args.as_of is not None else datetime.now(timezone.utc)
    except (TypeError, ValueError):
        parser.error("invalid clock")
    report = audit(
        as_of, releases=read_snapshot(args.releases), site_ledger=read_snapshot(args.site_ledger),
        social_reviews=read_snapshot(args.social_reviews), slot_state=read_snapshot(args.slot_state),
        histories=[read_snapshot(path) for path in args.history], x_permalinks=read_snapshot(args.x_permalinks),
    )
    print(json.dumps(report, ensure_ascii=True, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
