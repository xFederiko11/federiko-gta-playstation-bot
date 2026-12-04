"""Read-only inventory of owned article handoffs; no Buffer or X I/O."""
from __future__ import annotations

import argparse
from datetime import date, datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
from urllib.request import HTTPRedirectHandler, build_opener, Request
from zoneinfo import ZoneInfo

ROME = ZoneInfo("Europe/Rome")
BASE = "https://xfederiko11.github.io/gta-6/"
SITE_DATA = "https://raw.githubusercontent.com/xFederiko11/gta-6/main/data/"
STEMS = ("daily_editorial_queue", "daily_editorial_releases", "publication-events-v1")
LEDGERS = {
    "editorial-buffer-slots-v1.json": "entries",
    "editorial-autopilot-v137.json": "entries",
    "special-campaign-v139.json": "entries",
    "launch-watch-v134.json": "posts",
    "trophies-v142.json": "entries",
    "monitor-publication-v142.json": "entries",
}
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
HEX = re.compile(r"[a-f0-9]{64}")
OWNED_PREFIX = "https://github.com/xFederiko11/gta-6/blob/main/"
REVIEWED_RENDERERS = {"editorial/render_support_cards_v1.py", "editorial/media/streaming-cover-renderer-2026-12-01.py"}


def digest(row):
    return sha256(json.dumps(row, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def stamp(value):
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.tzinfo is None or dt.utcoffset() is None:
        raise ValueError("Timezone required")
    return dt


def index(rows):
    if not isinstance(rows, list):
        raise ValueError("Expected article list")
    result = {}
    for row in rows:
        ident = row["id"]
        if not SLUG.fullmatch(ident) or ident in result:
            raise ValueError("Invalid or duplicate article id")
        result[ident] = row
    return result


def review_matches(row, review, url, photo_reviews):
    """Match review metadata only. The consumer must recheck actual media bytes."""
    cover = row["cover"]
    raw = {k: v for k, v in row.items() if k not in {"published", "release_slot"}}
    media_sha = cover["sha256"]
    copy = review.get("copy")
    if (review.get("channels") != ["site", "x"] or review.get("article_sha256") != digest(raw)
            or not HEX.fullmatch(media_sha) or review.get("cover_sha256") != media_sha
            or not isinstance(copy, str) or not copy.strip() or len(copy) > 235
            or re.search(r"https?://|www\.", copy, re.I)):
        return False
    if cover["kind"] == "original_illustration":
        return (review.get("media_source") == OWNED_PREFIX + "editorial/media/" + row["id"] + ".jpg"
                and review.get("renderer") in {OWNED_PREFIX + r for r in REVIEWED_RENDERERS}
                and isinstance(review.get("rights"), str) and len(review["rights"].strip()) >= 50)
    if cover["kind"] == "approved_gameplay":
        matches = [r for r in photo_reviews if r.get("url") == url]
        return (len(matches) == 1 and matches[0].get("kind") == "approved_gameplay"
                and matches[0].get("sha256") == media_sha and matches[0].get("scope") == "site_and_social"
                and matches[0].get("review_status") == "documented_reuse_reviewed")
    return False


def record_status(entry):
    if entry.get("status") == "sent":
        if (entry.get("public_x_independently_checked") is True and entry.get("permalink")
                and (entry.get("receipt") or {}).get("outcome") == "sent_receipt"):
            return "PUBLISHED_X_VERIFIED"
        return "SENT_NO_INDEPENDENT_X_PROOF"
    if entry.get("status") == "scheduled" and entry.get("buffer_id") and entry.get("queue_confirmed_utc"):
        return "BUFFER_SCHEDULED_RECORDED_NOT_LIVE"
    return "ALREADY_RECORDED_DO_NOT_RECREATE"


def build(now, queue, releases, site_events, reviews, ledger, history, photo_reviews, sent_urls=()):
    if now.tzinfo is None:
        raise ValueError("Timezone required")
    queued, released, review_by_id = (index(rows) for rows in (queue, releases, reviews))
    if (ledger.get("schema") != "editorial-buffer-slots-v1"
            or not isinstance(ledger.get("entries"), dict) or not isinstance(ledger.get("pending", {}), dict)):
        raise ValueError("Unreadable publication ledger")
    existing = ledger["entries"]
    hold = stamp(ledger["buffer_resume_utc"]) if "buffer_resume_utc" in ledger else None
    hold = hold if hold and hold > now else None
    today = now.astimezone(ROME).date()
    earliest = (hold or now).astimezone(ROME).date()
    urls = {e.get("url") for e in [*existing.values(), *history] if isinstance(e, dict) and e.get("url")}
    prior_drafts = [e for e in [*existing.values(), *history] if isinstance(e, dict)]
    events = {(e.get("id"), e.get("revision"), e.get("url"), e.get("cover_sha256"))
              for e in site_events if e.get("state") == "PUBLISHED_SITE"}
    unresolved = []
    waiting = {}
    for ident, record in ledger.get("pending", {}).items():
        if ident not in existing and record.get("reason") in {
            "evergreen_unresolved_delivery", "evergreen_unreadable_ledger", "evergreen_uncertain",
        }:
            unresolved.append({"id": ident, "reason": record["reason"]})
            waiting[ident] = record["reason"]

    rows = []
    # Future site titles come before released items; they are not Buffer jobs.
    order = [*queued, *(i for i in released if i not in queued)]
    order.sort(key=lambda i: (i in released, i not in review_by_id))
    for ident in order:
        url = BASE + "articoli/" + ident + "/"
        row = released.get(ident) or queued[ident]
        review = review_by_id.get(ident)
        item = {"id": ident, "title": row["title"], "canonical": url,
                "site_release_record": ident in released, "site_public_event": False}
        if ident in released and isinstance(row.get("cover"), dict):
            item["site_public_event"] = (ident, digest(row), url, row["cover"].get("sha256")) in events
        if review:
            item["valid_through_rome"] = date.fromisoformat(review["valid_through"]).isoformat()
        if ident in existing:
            item["stage"] = record_status(existing[ident])
        elif url in sent_urls:
            item["stage"] = "STORED_SENT_WITH_X_LINK_DO_NOT_RECREATE"
        elif url in urls or any((row.get("cover", {}).get("sha256")
                                and r.get("cover_sha256") == row["cover"]["sha256"])
                               or (review and isinstance(r.get("text"), str)
                                   and isinstance(review.get("copy"), str) and review["copy"].strip()
                                   and review["copy"] in r["text"]) for r in prior_drafts):
            item["stage"] = "DUPLICATE_PREVIOUS_RECORD_DO_NOT_RECREATE"
        elif not review:
            item["stage"] = "NEEDS_SOCIAL_AND_MEDIA_REVIEW"
        elif not review_matches(row, review, url, photo_reviews):
            item["stage"] = "NEEDS_MATCHING_ARTICLE_AND_MEDIA_REVIEW"
        else:
            reviewed = date.fromisoformat(review["reviewed_on"])
            expiry = date.fromisoformat(review["valid_through"])
            if not reviewed <= today <= expiry:
                item["stage"] = "NEEDS_CURRENT_REVIEW"
            elif expiry < earliest:
                item["stage"] = "NEEDS_REVIEW_BEYOND_BUFFER_HOLD"
            elif ident in waiting:
                item["stage"] = "EXISTING_DELIVERY_HOLD"
                item["last_consumer_reason"] = waiting[ident]
            else:
                item["draft_copy"] = review["copy"]
                if ident not in released or not item["site_public_event"]:
                    item["stage"] = "DRAFT_WAITING_SITE_PUBLIC_PROOF"
                elif hold:
                    item["stage"] = "DRAFT_WAITING_BUFFER_HOLD"
                else:
                    item["stage"] = "DRAFT_FOR_NATURAL_CONSUMER_RECHECK"
        rows.append(item)
    return {
        "schema": "botx-next-articles-readiness-v1",
        "generated_utc": now.astimezone(timezone.utc).isoformat(),
        "buffer_resume_not_before_rome": hold.astimezone(ROME).isoformat() if hold else None,
        "buffer_live_queue_count": None,
        "rows": rows,
        "existing_delivery_holds": unresolved,
    }


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def load_site(stem):
    if stem not in STEMS:
        raise ValueError("Unknown public input")
    url = SITE_DATA + stem + ".json"
    with build_opener(NoRedirect()).open(Request(url, headers={"Accept": "application/json"}), timeout=12) as res:
        data = res.read(600001)
    if len(data) > 600000:
        raise ValueError("Publication input too large")
    return json.loads(data)


def load_local(root, name):
    return json.loads((root / name).read_text(encoding="utf-8"))


def claimed_receipt_urls(root, now):
    """Reuse the project’s independently generated receipt evidence, no remote lookup."""
    from launch_delivery_audit_v1 import RECEIPTS, valid_receipts
    if not (root / RECEIPTS).exists():
        return set()
    return {entry[0] for entry in valid_receipts(load_local(root, RECEIPTS), now).values()}


def filter_delivered_reviews(reviews, root, now):
    # A true new substantial revision has its own separately reviewed identity;
    # ordinary new-article claims cannot reuse an already delivered canonical.
    sent_urls = claimed_receipt_urls(root, now)
    return [r for r in reviews if r.get("publication_type") == "substantial_update"
            or BASE + "articoli/" + r["id"] + "/" not in sent_urls]


def run(root, now, get=load_site):
    queue, releases, event_doc = (get(stem) for stem in STEMS)
    if event_doc.get("schema") != "botx-publication-events-v1" or not isinstance(event_doc["events"], dict):
        raise ValueError("Invalid site event journal")
    state = root / ".state"
    ledger = load_local(state, "editorial-buffer-slots-v1.json")
    history = []
    for name, field in LEDGERS.items():
        if name != "editorial-buffer-slots-v1.json" and (state / name).exists():
            history.extend(load_local(state, name)[field].values())
    reviews = load_local(root, "daily-article-social-review-v1.json")["items"]
    photos = load_local(root, "photo-rights-review-v1.json")["records"]
    return build(now, queue, releases, event_doc["events"].values(), reviews, ledger, history, photos,
                 claimed_receipt_urls(root, now))


def markdown(report):
    if report.get("data_available") is False:
        return "## Prossimi articoli → X\n\nDati pubblici o registri non verificabili; nessuna disponibilità dedotta.\n"
    clean = lambda v: str(v).replace("|", "&#124;").replace("<", "&lt;").replace(">", "&gt;").replace("\n", " ")
    lines = ["## Prossimi articoli → X (sola lettura)", "",
             "Non è la coda Buffer. Nessuna prenotazione, invio o orario è assegnato da questo report.",
             "Prima del primo slot consentito, il consumer naturale ricontrolla articolo pubblico, canonical, fonti, media, deduplica e vincoli Buffer.",
             "Pausa locale fino a: " + (report["buffer_resume_not_before_rome"] or "nessuna pausa attiva registrata") + ".", "",
             "| Articolo | Prova sito | Prossimo passo |", "| --- | --- | --- |"]
    labels = {
        "PUBLISHED_X_VERIFIED": "Su X, verifica indipendente registrata",
        "SENT_NO_INDEPENDENT_X_PROOF": "Sent registrato; permalink non verificato",
        "BUFFER_SCHEDULED_RECORDED_NOT_LIVE": "Prenotazione storica; stato live non verificato",
        "ALREADY_RECORDED_DO_NOT_RECREATE": "Tentativo in registro; non ricreare",
        "STORED_SENT_WITH_X_LINK_DO_NOT_RECREATE": "Sent + link X in ricevute; non ricreare",
        "DUPLICATE_PREVIOUS_RECORD_DO_NOT_RECREATE": "Duplicato di un record; non ricreare",
        "NEEDS_SOCIAL_AND_MEDIA_REVIEW": "Serve revisione social e media",
        "NEEDS_MATCHING_ARTICLE_AND_MEDIA_REVIEW": "Titolo o media non corrispondono alla review",
        "NEEDS_CURRENT_REVIEW": "Serve review valida alla data corrente",
        "NEEDS_REVIEW_BEYOND_BUFFER_HOLD": "Review scade prima della riapertura",
        "EXISTING_DELIVERY_HOLD": "Attesa esito di una consegna esistente",
        "DRAFT_WAITING_SITE_PUBLIC_PROOF": "Bozza pronta, attende prova della pagina pubblica",
        "DRAFT_WAITING_BUFFER_HOLD": "Bozza pronta, attende fine pausa Buffer",
        "DRAFT_FOR_NATURAL_CONSUMER_RECHECK": "Bozza al prossimo controllo naturale",
    }
    for row in report["rows"]:
        proof = "Evento pubblico" if row["site_public_event"] else ("Release, prova pubblica assente" if row["site_release_record"] else "Attende uscita")
        lines.append(f"| {clean(row['title'])} | {proof} | {labels[row['stage']]} |")
    lines += ["", f"**Attese di consegna già nel registro: {len(report['existing_delivery_holds'])}.** Non sono nuove proposte; non reinviare le prenotazioni esistenti.", ""]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--format", choices=("json", "markdown"), default="json")
    args = parser.parse_args()
    try:
        report = run(args.root, datetime.now(timezone.utc))
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        report = {"schema": "botx-next-articles-readiness-v1", "data_available": False,
                  "buffer_live_queue_count": None, "rows": []}
    print(markdown(report) if args.format == "markdown" else json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
