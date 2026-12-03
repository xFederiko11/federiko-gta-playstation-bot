"""Offline selector for grounded X drafts; there are no send or fetch capabilities."""
from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone
from html import escape
import json
from pathlib import Path
import re
import unicodedata
from urllib.parse import urlsplit

INPUT_SCHEMA = "gta6-x-contextual-input-v1"
REPORT_SCHEMA = "gta6-x-contextual-review-v1"
QUOTAS = {"it": 2, "en": 3}
MAX_POST_AGE = timedelta(hours=48)
MAX_READ_AGE = timedelta(hours=12)
MAX_INPUT = 60
POST = re.compile(r"https://(?:www\.)?(?:x\.com|twitter\.com)/([a-z0-9_]{1,15})/status/([0-9]{8,25})/?", re.I)
POST_ID = re.compile(r"[0-9]{8,25}")
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
REPLY_SPAM = re.compile(r'(?i)https?://|\bwww\.|(?<!\w)[#@]\w|\b[\w-]+\.(?:com|net|org|it|io|gg|tv|me|co)\b')
SPOILERS_OR_PROMOS = re.compile(r"(?i)\b(?:giveaway|follow\s*back|seguimi|spoilers?|leak(?:ed|s)?|airdrop)\b")
EVIDENCE_TYPES = frozenset({"x_api_v2_recent_search", "x_official_oembed", "manual_original"})


def stamp(raw):
    value = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("Timezone-aware evidence required")
    return value.astimezone(timezone.utc)


def key(value):
    text = unicodedata.normalize("NFKD", value.casefold())
    return " ".join(re.findall(r"\w+", "".join(c for c in text if not unicodedata.combining(c))))


def valid_link(value):
    if not isinstance(value, str) or re.search(r'[\s<>()\[\]\\]', value):
        return False
    try:
        p = urlsplit(value)
        return bool(p.scheme == "https" and p.hostname and not p.username and not p.password
                    and p.port in (None, 443) and not p.query and not p.fragment)
    except ValueError:
        return False


def safe_plain(value, lower, upper):
    return isinstance(value, str) and lower <= len(value) <= upper and value == value.strip() and all(
        c == '\n' or c.isprintable() for c in value)


def normalize(row, now):
    if not isinstance(row, dict):
        return None, "invalid_entry"
    post_url = row.get("post_url")
    match = POST.fullmatch(post_url or "") if isinstance(post_url, str) else None
    if not match or match[1].casefold() == "xfederiko11":
        return None, "no_exact_public_target"
    lang = row.get("language")
    if not isinstance(lang, str) or lang not in QUOTAS or row.get("reply_language") != lang:
        return None, "language_not_confirmed"
    proof = row.get("verified_by")
    if (not isinstance(proof, str) or proof not in EVIDENCE_TYPES or row.get("original_read") is not True
            or row.get("reply_settings") != "everyone"):
        return None, "no_verified_open_context"
    try:
        published, read = stamp(row["published_utc"]), stamp(row["original_read_utc"])
    except (ValueError, KeyError, TypeError, AttributeError):
        return None, "invalid_evidence_time"
    if not (timedelta(0) <= now-published <= MAX_POST_AGE and published <= read <= now
            and now-read <= MAX_READ_AGE):
        return None, "stale_or_future"
    excerpt, anchor, note, reply = (row.get(k) for k in ("source_excerpt", "context_anchor", "why_reply", "draft_reply"))
    if not all(safe_plain(v, low, high) for v, low, high in (
            (excerpt, 25, 100), (anchor, 8, 70), (note, 18, 220), (reply, 24, 260))):
        return None, "insufficient_context"
    anchor_key = key(anchor)
    citation_words = {term for term in anchor_key.split() if len(term) >= 4}
    if (len(anchor_key.split()) < 2 or f" {anchor_key} " not in f" {key(excerpt)} "
            or not citation_words.intersection(key(reply).split())):
        return None, "unanchored_context"
    if not (len(key(reply).split()) >= 5 and not REPLY_SPAM.search(reply)
            and not SPOILERS_OR_PROMOS.search(reply + " " + excerpt)
            and sum(1 if ord(ch) <= 0x10FF or 0x2000 <= ord(ch) <= 0x2037 else 2 for ch in reply) <= 260):
        return None, "spam_like_or_overlong"
    idea = row.get("idea_key")
    if not isinstance(idea, str) or not 8 <= len(idea) <= 80 or not SLUG.fullmatch(idea):
        return None, "missing_dedupe_key"
    kind = row.get("draft_kind")
    source = row.get("fact_source")
    if kind not in ("observation", "question", "verified_fact"):
        return None, "missing_reply_basis"
    if kind == "question" and "?" not in reply:
        return None, "unmarked_question"
    if kind == "verified_fact":
        if not isinstance(source, dict) or not valid_link(source.get("url")) or not safe_plain(source.get("supports"), 15, 170):
            return None, "fact_without_source"
        try:
            checked = stamp(source["checked_utc"])
        except (ValueError, KeyError, TypeError, AttributeError):
            return None, "fact_without_source"
        if not timedelta(0) <= now-checked <= MAX_READ_AGE:
            return None, "stale_fact_source"
    else:
        source = None
    return {
        "post_id": match[2], "author": "@" + match[1], "url": f"https://x.com/{match[1]}/status/{match[2]}",
        "language": lang, "published_utc": published.isoformat(), "original_read_utc": read.isoformat(),
        "verified_by": row["verified_by"], "source_excerpt": excerpt, "context_anchor": anchor,
        "why_reply": note, "draft_kind": kind, "draft_reply": reply, "fact_source": source,
        "idea_key": idea, "state": "draft_pending_human_review",
    }, None


def ids_from(data, name):
    values = data.get(name, [])
    if not isinstance(values, list) or not all(isinstance(v, str) and POST_ID.fullmatch(v) for v in values):
        raise ValueError("Invalid history IDs: " + name)
    return set(values)


def select(data, now):
    if not isinstance(now, datetime) or now.tzinfo is None or now.utcoffset() is None:
        raise ValueError("Timezone-aware run required")
    now = now.astimezone(timezone.utc)
    if not isinstance(data, dict) or data.get("schema") != INPUT_SCHEMA:
        raise ValueError("Unknown draft input schema")
    rows = data.get("candidates")
    if not isinstance(rows, list) or len(rows) > MAX_INPUT:
        raise ValueError("Provide at most 60 verified post candidates")
    shown, sent = (ids_from(data, name) for name in ("previously_suggested_ids", "manual_sent_ids"))
    counts, valid = {}, []

    def reject(reason):
        counts[reason] = counts.get(reason, 0) + 1

    opted_out = data.get("excluded_authors", [])
    if not isinstance(opted_out, list) or not all(isinstance(a, str) and re.fullmatch(r"@?[A-Za-z0-9_]{1,15}", a) for a in opted_out):
        raise ValueError("Invalid excluded authors")
    opted_out = {a.lstrip("@").lower() for a in opted_out}
    for row in rows:
        item, why = normalize(row, now)
        if why:
            reject(why)
        elif item["author"].lstrip("@").lower() in opted_out:
            reject("excluded_author")
        elif item["post_id"] in sent:
            reject("manual_receipt_already_sent")
        elif item["post_id"] in shown:
            reject("already_suggested")
        else:
            valid.append(item)
    # Conflicting author/language evidence is not a reviewable target.
    identities = {}
    for item in valid:
        identities.setdefault(item["post_id"], set()).add((item["author"].lower(), item["language"]))
    consistent = []
    for item in valid:
        if len(identities[item["post_id"]]) == 1:
            consistent.append(item)
        else:
            reject("conflicting_post_identity")
    valid = consistent
    # Prefer newest evidence; deterministic ties do not depend on feed order.
    valid.sort(key=lambda i: (stamp(i["published_utc"]), stamp(i["original_read_utc"]), i["post_id"],
                              i["url"], i["idea_key"], key(i["draft_reply"])), reverse=True)
    by_language = {lang: [r for r in valid if r["language"] == lang] for lang in QUOTAS}
    used_ids, authors, ideas, phrasing = set(), set(), set(), set()
    posts = []
    for language in ("it", "en", "en", "it", "en"):
        queue = by_language[language]
        while queue:
            row = queue.pop(0)
            who, idea, reply = row["author"].lower(), row["idea_key"], key(row["draft_reply"])
            if row["post_id"] in used_ids or who in authors or idea in ideas or reply in phrasing:
                reject("duplicate_post_author_idea_or_copy")
                continue
            used_ids.add(row["post_id"])
            authors.add(who)
            ideas.add(idea)
            phrasing.add(reply)
            posts.append(row)
            break
    selected = {lang: sum(i["language"] == lang for i in posts) for lang in QUOTAS}
    return {
        "schema": REPORT_SCHEMA, "generated_utc": now.isoformat(),
        "target": QUOTAS.copy(), "selected": selected,
        "unfilled": {lang: QUOTAS[lang]-selected[lang] for lang in QUOTAS},
        "posts": posts, "rejected": counts, "manual_only": True, "interactions_performed": 0,
    }


def safe_markdown(text):
    text = escape(" ".join(text.split()))
    return re.sub(r"([\\`*_{}\[\]()<>#+!|])", r"\\\1", text)


def markdown(report):
    if report["schema"] != REPORT_SCHEMA or report["manual_only"] is not True:
        raise ValueError("Only manual-review output is supported")
    out = ["# GTA VI · Coda X per revisione umana", "",
           f"Italia: {report['selected']['it']}/2 · Inglese globale: {report['selected']['en']}/3", "",
           "Gli spazi mancanti rimangono vuoti. Nessun invio, link al compositore, like o repost.", ""]
    for i, item in enumerate(report["posts"], 1):
        out.extend([f"## {i}. {item['author']} ({item['language']})", "",
                    f"[Apri il post originale]({item['url']})", "",
                    f"Dettaglio letto: {safe_markdown(item['context_anchor'])}", "",
                    f"Perché rispondere: {safe_markdown(item['why_reply'])}", ""])
        if source := item["fact_source"]:
            out.extend([f"Controllo dichiarato: {safe_markdown(source['supports'])} ([fonte]({source['url']}))", ""])
        out.extend(["Bozza da rileggere:", "", *("    " + line for line in item["draft_reply"].splitlines()), ""])
    return "\n".join(out) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input",type=Path)
    parser.add_argument("--markdown",action="store_true")
    args = parser.parse_args()
    with args.input.open("rb") as f:
        raw = f.read(500_001)
    if len(raw) > 500_000:
        raise SystemExit("Draft input exceeds size limit")
    report = select(json.loads(raw), datetime.now(timezone.utc))
    print(markdown(report) if args.markdown else json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
