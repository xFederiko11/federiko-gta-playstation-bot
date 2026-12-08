"""Public GTA VI Featured News fallback. Discovery only, never dispatch."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
import re
from urllib.parse import urljoin, urlsplit

from bs4 import BeautifulSoup
import requests

PRODUCT_PAGE = "https://www.rockstargames.com/VI"
HOSTS = {"www.rockstargames.com", "rockstargames.com"}
ARTICLE = re.compile(r"/newswire/article/([A-Za-z0-9]{5,32})(?:/[A-Za-z0-9_-]+)?/?\Z")
GAME = re.compile(r"\b(?:grand theft auto\s+vi|gta\s*(?:vi|6))\b", re.I)
OTHER_GAME = re.compile(r"\b(?:gta\s*online|grand theft auto\s+online)\b", re.I)
MONTHS = ("January February March April May June July August September October November December").split()
DATE = re.compile(r"(" + "|".join(MONTHS) + r")\s+(\d{1,2}),\s+(20\d{2})\Z")
MAX_BYTES = 2_500_000


@dataclass(frozen=True)
class Card:
    article_id: str
    url: str
    title: str
    date_label: date


def article_identity(href):
    if not isinstance(href, str) or not href:
        return None
    try:
        parts = urlsplit(urljoin(PRODUCT_PAGE, href))
        if (parts.scheme != "https" or parts.hostname not in HOSTS or parts.username
                or parts.password or parts.port not in (None, 443)):
            return None
        match = ARTICLE.fullmatch(parts.path)
        return match.group(1).lower() if match else None
    except ValueError:
        return None


def parse_featured(html):
    root = BeautifulSoup(html, "html.parser")
    headings = [h for h in root.find_all(re.compile(r"^h[1-6]$"))
                if h.get_text(" ", strip=True).casefold() == "featured news"]
    if len(headings) != 1:
        return ()
    # Current Rockstar structure: heading row and cards share a wrapper.
    # Do not broaden to document/body or pick unsupported recommendations.
    for container in list(headings[0].parents)[:3]:
        if container.name in ("main", "body", "html", "[document]"):
            break
        rows = {}
        conflicts = set()
        for link in container.select("a[href]"):
            ident = article_identity(link["href"])
            if not ident:
                continue
            heading = link.find(re.compile(r"^h[1-6]$"))
            title = " ".join(heading.get_text(" ", strip=True).split()) if heading else ""
            if not 10 <= len(title) <= 220 or not GAME.search(title) or OTHER_GAME.search(title):
                continue
            labels = {m.groups() for node in link.select("p,time")
                      if (m := DATE.fullmatch(node.get_text(" ", strip=True)))}
            if len(labels) != 1:
                continue
            month, day, year = labels.pop()
            try:
                dated = date(int(year), MONTHS.index(month) + 1, int(day))
            except ValueError:
                continue
            row = Card(ident, f"https://www.rockstargames.com/newswire/article/{ident}", title, dated)
            if ident in rows and rows[ident] != row:
                conflicts.add(ident)
            rows[ident] = row
        if rows:
            return tuple(row for ident, row in rows.items() if ident not in conflicts)[:6]
    return ()


def fetch_featured():
    """Fetch one public Rockstar page. No retry, redirect, alternate route or media."""
    with requests.get(PRODUCT_PAGE, timeout=(3, 5), allow_redirects=False, stream=True,
                      headers={"Accept-Language": "en-US,en;q=0.9"}) as response:
        response.raise_for_status()
        if response.status_code != 200 or response.url != PRODUCT_PAGE:
            raise ValueError("featured_redirect_or_http")
        body = bytearray()
        for chunk in response.iter_content(chunk_size=16384):
            body.extend(chunk)
            if len(body) > MAX_BYTES:
                raise ValueError("featured_too_large")
    return bytes(body)


def review_notes(today, known_urls=(), *, fetch=None):
    """Report partial coverage explicitly; candidates are not sendable events."""
    try:
        cards = parse_featured((fetch or fetch_featured)())
    except (requests.RequestException, ValueError):
        return ["featured_fallback_unavailable"]
    if not cards:
        return ["featured_fallback_missing_or_unrecognized"]
    known = {article_identity(url) for url in known_urls}
    fresh = [x for x in cards if x.article_id not in known and 0 <= (today - x.date_label).days <= 1]
    result = [f"featured_partial_coverage cards={len(cards)} review_only={len(fresh)}"]
    result += [f"featured_review_only listed={x.date_label.isoformat()} {x.url} {x.title}"
               for x in sorted(fresh, key=lambda x: x.date_label, reverse=True)]
    return result
