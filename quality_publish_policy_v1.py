"""Single conservative publication policy for GTA VI Italia, effective 23 Nov 2026.

Goal: two to five useful original X posts, 07:00-23:00 Rome.
Never fabricate a post just to reach the goal. A two-part thread counts as
ONE original post and TWO X messages; both have separate safety budgets.
A Buffer reservation is not proof of delivery.

Verified urgent announcements still need a separate source test and have a
sub-limit inside the shared daily cap, never extra posts. No automatic replies
to third-party conversations, no new paid service.
"""
from __future__ import annotations
from datetime import datetime, timedelta, date, time
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo
import re

ZONE = ZoneInfo("Europe/Rome")
START = date(2026, 11, 23)
CURRENT_CADENCE_START = date(2026, 12, 6)
DAILY_GOAL_MIN = 2
DAILY_GOAL_MAX = 5
ORDINARY_LIMIT_POSTS_24H = DAILY_GOAL_MAX
ORDINARY_LIMIT_MESSAGES_24H = 12  # separate conservative thread safety budget
HOUR_START = time(7, 0)
HOUR_END = time(23, 0)
ORDINARY_MIN_GAP = timedelta(minutes=120)
URGENT_LIMIT_24H = 2
URGENT_MIN_GAP = ORDINARY_MIN_GAP
URGENT_RE = re.compile(
    r"\b(?:hotfix|patch|update|aggiornament[oi]|server(?:s)?\s+(?:down|offline)|"
    r"outage|interruzion[ei]|rinviat[oa]|postponed|delayed|"
    r"release\s+date|data\s+di\s+uscita|security\s+alert|"
    r"manutenzion[ei]\s+straordinar[ia]|emergency)\b", re.I)
TRUSTED_HOSTS = {
    "rockstargames.com", "support.rockstargames.com",
    "www.rockstargames.com", "blog.playstation.com",
    "www.playstation.com", "playstation.com",
}


def local(now: datetime) -> datetime:
    if now.tzinfo is None or now.utcoffset() is None:
        raise ValueError("Aware date/time required")
    return now.astimezone(ZONE)


def ordinary_hours(now: datetime) -> bool:
    clock = local(now).time().replace(tzinfo=None)
    return HOUR_START <= clock < HOUR_END


def verified_urgent(event: dict) -> bool:
    """Fail closed: official verified source AND meaningful urgent subject.

    A routine marketing post or a post by a community member is never breaking.
    This check does not pretend to prove that a page's contents were read; the
    separate official monitor owns original-source validation.
    """
    if not isinstance(event, dict) or event.get("trust") != "official":
        return False
    target = event.get("source_url", "")
    if not isinstance(target, str):
        return False
    try:
        uri = urlsplit(target)
        if (uri.scheme != "https" or uri.hostname not in TRUSTED_HOSTS
                or uri.username or uri.password or uri.port not in (None, 443)):
            return False
    except ValueError:
        return False
    headline = str(event.get("title") or event.get("headline") or "")
    if not headline or len(headline) > 300:
        return False
    return bool(URGENT_RE.search(headline))


def publication_budget(due: datetime, events: list[dict], *, units: int = 1) -> tuple[bool, str]:
    """Count all original posts including news and future reservations.

    Enforce both the Europe/Rome calendar day and a conservative rolling window.
    The second check also protects a window ending on a later reserved post.
    """
    day = local(due).date()
    rows = [row for row in events if row.get("status") != "rejected"]
    if sum(local(row["at"]).date() == day for row in rows) >= DAILY_GOAL_MAX:
        return False, "global_five_post_cap"
    window = timedelta(hours=24)
    for end in [due, *(row["at"] for row in rows if due < row["at"] <= due + window)]:
        relevant = [row for row in rows if end - window <= row["at"] <= end]
        if len(relevant) >= ORDINARY_LIMIT_POSTS_24H:
            return False, "global_five_post_cap"
        if units + sum(row.get("units", 1) for row in relevant) > ORDINARY_LIMIT_MESSAGES_24H:
            return False, "ordinary_twelve_message_safety_cap"
    return True, "ready"


def report(now: datetime) -> dict:
    return {
        "date": local(now).date().isoformat(),
        "timezone": "Europe/Rome",
        "ordinary_window": "07:00-23:00",
        "ordinary_goal_posts": [DAILY_GOAL_MIN, DAILY_GOAL_MAX],
        "ordinary_post_cap_rolling_24h": ORDINARY_LIMIT_POSTS_24H,
        "global_post_cap_rome_day": DAILY_GOAL_MAX,
        "ordinary_message_safety_cap_rolling_24h": ORDINARY_LIMIT_MESSAGES_24H,
        "emergency_cap_rolling_24h": URGENT_LIMIT_24H,
        "filler_posts": False,
        "automatic_external_replies": False,
    }


EVERGREEN_MIN_GAP = timedelta(hours=20)
EVERGREEN_SOURCES = frozenset({
    "Guide GTA VI Italia", "Rilanci GTA VI Italia", "Infografiche GTA VI Italia",
    "PowerPyx Tips", "Trofei GTA VI",
})


def is_priority_news(item: dict) -> bool:
    """Source-verified urgency is editorial metadata, independent of media."""
    return verified_urgent(item)


def is_evergreen(item: dict) -> bool:
    """Classify curated guide families conservatively; live source news is separate."""
    if is_priority_news(item):
        return False
    return (item.get("source") in EVERGREEN_SOURCES
            or item.get("media_mode") == "approved_original_infographic"
            or "rotation_variant" in item or item.get("evergreen") is True)
