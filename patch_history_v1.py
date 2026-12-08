"""Minimal factual patch evidence from a successful official monitor read.

Never fetches, publishes, translates, mirrors patch notes, or guesses versions.
The existing history database persists dated observations and source revisions.
"""
from datetime import datetime, timezone
from hashlib import sha256
import json
import re
from urllib.parse import urljoin, urlsplit

from bs4 import BeautifulSoup, Comment

OFFICIAL_ARTICLE = "https://support.rockstargames.com/articles/sN5pEdFYZdlvijKXd6xpJ/grand-theft-auto-vi-launch-updates-ps5-xbox-series-x-or-s"
TITLE = re.compile(r"^Grand Theft Auto VI Launch Updates\s*\(PS5\s*/\s*Xbox Series X\|S\)$", re.I)
DATE_HEADING = re.compile(r"^\[((?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},\s+\d{4})\]\s*[-–—]\s*\S", re.I)
NOTE = re.compile(r"^(?:Fixed|Added|Improved|Resolved|Updated|Addressed|Removed|Adjusted|Enabled|Disabled|Optimized|Increased|Decreased|Reduced|Changed|Corrected|Made|Implemented)\b", re.I)
STANDALONE_PATH = re.compile(
    r"^/articles/[A-Za-z0-9_-]+/(?:gtavi|gta-vi|grand-theft-auto-vi)-title-update-"
    r"(?P<version>[0-9]{3}-[0-9]{3}-[0-9]{3})-notes-ps5-xbox-series-x-or-s$"
)
STANDALONE_TITLE = re.compile(
    r"^(?:GTAVI|GTA VI|Grand Theft Auto VI) Title Update (?P<version>[0-9]{3}\.[0-9]{3}\.[0-9]{3})"
    r" Notes\s*\(PS5\s*/\s*Xbox Series X\|S\)$", re.I
)
STANDALONE_DATE = re.compile(r"^\[([A-Za-z]+ [0-9]{1,2}, [0-9]{4})\]$")
MAX_PATCH_ITEMS = 300
HELP = re.compile(r"^(?:Still need help\??|Submit a Request)$", re.I)


def normalize(value):
    return " ".join(value.split())


def _standalone_source(url):
    """Recognize only public Rockstar Support paired-platform patch notes."""
    try:
        parts = urlsplit(url)
        if (parts.scheme != "https" or parts.netloc != "support.rockstargames.com"
                or parts.fragment or (parts.query and not re.fullmatch(r"pubDate=[0-9]{8}", parts.query))):
            return None
        match = STANDALONE_PATH.fullmatch(parts.path.removesuffix("/"))
        if match:
            return ("https://support.rockstargames.com" + parts.path.removesuffix("/"),
                    match["version"].replace("-", "."))
    except (AttributeError, TypeError, ValueError):
        pass
    return None


def patch_article_identity(url):
    if url == OFFICIAL_ARTICLE:
        return url
    result = _standalone_source(url)
    return result[0] if result else None


def _patch_day(text, observed):
    try:
        day = datetime.strptime(text, "%B %d, %Y").date()
    except ValueError:
        return None
    return day if day.year >= 2026 and day <= observed.date() else None


def _own_item_text(node):
    # Avoid counting every nested detail as a top-level change, while including
    # their text and position in the digest so edits still change the revision.
    return normalize(" ".join(str(value) for value in node.find_all(string=True)
                              if not isinstance(value, Comment) and value.find_parent("li") is node))


def _parse_standalone(article, source, version, observed):
    sections = {}
    seen_groups = set()
    notes_day = None
    for node in article.find_all(["h2", "h3", "h4", "h5", "h6", "p", "li"]):
        owning_item = node.find_parent("li")
        if node.name != "li":
            if owning_item is not None:
                continue
            text = normalize(node.get_text(" ", strip=True))
            if HELP.fullmatch(text):
                break
            match = STANDALONE_DATE.fullmatch(text)
            if match:
                day = _patch_day(match[1], observed)
                if (day is None or day in sections
                        or (notes_day is not None and not sections[notes_day]["items"])):
                    return []
                notes_day = day
                sections[day] = {"items": [], "detail_count": 0}
            elif re.match(r"^\[[A-Za-z]+\s+[0-9]", text):
                return []
            elif notes_day is not None and node.name == "p" and NOTE.match(text) and text.endswith(":"):
                # Rockstar also introduces a group with a paragraph followed
                # by its own list, rather than nesting the list inside an li.
                sibling = node.find_next_sibling()
                if sibling is not None and sibling.name in ("ul", "ol"):
                    section = sections[notes_day]
                    if (len(text) > 4000 or len(section["items"]) + section["detail_count"] >= MAX_PATCH_ITEMS
                            or not sibling.find("li", recursive=False)):
                        return []
                    item = {"change": text, "details": []}
                    section["items"].append(item)
                    seen_groups.add(id(sibling))
            continue

        if notes_day is None:
            continue
        section = sections[notes_day]
        items = section["items"]
        if node.parent.name not in ("ul", "ol") or len(items) + section["detail_count"] >= MAX_PATCH_ITEMS:
            return []
        text = _own_item_text(node)
        if not text or len(text) > 4000:
            return []
        if id(node.parent) in seen_groups:
            items[-1]["details"].append(text)
            section["detail_count"] += 1
        elif owning_item is None:
            if not NOTE.match(text):
                return []
            items.append({"change": text, "details": []})
        else:
            if (not items or owning_item.find_parent("li") is not None
                    or id(owning_item.parent) in seen_groups):
                return []
            items[-1]["details"].append(text)
            section["detail_count"] += 1
    if not sections or not sections[notes_day]["items"]:
        return []
    return [{
        "game": "GTA VI", "platform": "common", "region": "global", "version": version,
        "event_type": "official_patch_notes_available", "metric_kind": "availability",
        "occurred_at": day.isoformat(), "date_precision": "date", "source_url": source,
        "source_tier": "primary", "verification": "verified",
        "observed_at": observed.isoformat(timespec="seconds").replace("+00:00", "Z"),
        "notes": "Versione e data indicate nelle note Rockstar. Non provano ora di rilascio, dimensione o test nel gioco.",
        "metadata": {"kind": "official_patch_note_metadata_v1", "platforms": ["PS5", "Xbox Series X|S"],
                     "entry_count": len(section["items"]), "detail_count": section["detail_count"],
                     "content_sha256": sha256(json.dumps(section["items"], ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()}
    } for day, section in sorted(sections.items())]


def parse_patch_records(raw, url, observed_at):
    """Return only dated, attributable metadata; fail closed on unknown format.

    The source is the exact known Rockstar article, not a search result or
    arbitrary page. A heading without recognized list entries is not evidence.
    """
    standalone = _standalone_source(url)
    if (url != OFFICIAL_ARTICLE and standalone is None) or not isinstance(raw, str) or len(raw)>2_000_000:
        return []
    try:
        observed = datetime.fromisoformat(observed_at.replace("Z", "+00:00"))
        if observed.tzinfo is None:
            return []
        observed = observed.astimezone(timezone.utc)
    except (AttributeError, TypeError, ValueError):
        return []
    soup = BeautifulSoup(raw, "html.parser")
    article = soup.select_one("article:has([data-testid='page-title'])")
    if article is None:
        return []
    title = article.select_one("[data-testid='page-title']")
    if title is None:
        return []
    heading = normalize(title.get_text(" ", strip=True))
    if standalone:
        source, version = standalone
        match = STANDALONE_TITLE.fullmatch(heading)
        if not match or match["version"] != version:
            return []
        # An explicit canonical must agree with the exact source, not a
        # similarly titled page on a redirected host or a different build.
        for canonical in soup.select("link[rel=canonical]"):
            href = canonical.get("href", "")
            if not href or _standalone_source(urljoin(source, href)) != standalone:
                return []
    elif not TITLE.fullmatch(heading):
        return []
    for node in article.select("nav,aside,footer,script,style,noscript,[hidden],[aria-hidden='true']"):
        if node.parent is not None:
            node.decompose()
    if standalone:
        return _parse_standalone(article, *standalone, observed)

    dated = {}
    active = None
    for node in article.find_all(["h2","h3","h4","h5","h6","p","li"]):
        if node.name != "li" and node.find_parent("li"):
            continue
        if node.name == "li" and node.find_parent("li"):
            return []  # unknown nested list format; do not miscount
        text = normalize(node.get_text(" ", strip=True))
        if node.name != "li":
            if HELP.fullmatch(text):
                break
            match = DATE_HEADING.match(text)
            if match:
                try:
                    day = datetime.strptime(match.group(1), "%B %d, %Y").date()
                except ValueError:
                    return []
                if day > observed.date() or day.year < 2026:
                    return []
                active = day.isoformat()
                dated.setdefault(active, [])
            elif text.startswith("[") and re.match(r"^\[[A-Za-z]+\s+\d",text):
                return []  # changed heading syntax: require review
            continue
        if active is None:
            continue
        if node.parent.name not in ("ul","ol") or not NOTE.match(text):
            return []  # do not partially publish an unfamiliar dated section
        dated[active].append(text)
    if not dated or any(not entries or len(entries)>300 for entries in dated.values()):
        return []
    result = []
    for day, entries in sorted(dated.items()):
        result.append({
            "game":"GTA VI", "platform":"common", "region":"global",
            "event_type":"official_patch_notes_available", "metric_kind":"availability",
            "occurred_at":day, "date_precision":"date", "source_url":OFFICIAL_ARTICLE,
            "source_tier":"primary", "verification":"verified",
            "observed_at":observed.isoformat(timespec="seconds").replace("+00:00","Z"),
            "notes":"Data delle note Rockstar osservata dal monitor. Non prova numero di build, dimensione o test nel gioco.",
            "metadata":{"kind":"official_patch_note_metadata_v1", "platforms":["PS5","Xbox Series X|S"],
                        "entry_count":len(entries),
                        "content_sha256":sha256("\n".join(entries).encode("utf-8")).hexdigest()}
        })
    return result
