from datetime import datetime
from difflib import SequenceMatcher
import re
from urllib.parse import urlparse


def detect_platform(url: str) -> str:
    host = (urlparse(url).netloc or "").lower()
    if "lu.ma" in host or "luma." in host:
        return "luma"
    if "meetup.com" in host:
        return "meetup"
    if "eventbrite." in host:
        return "eventbrite"
    return "other"


def normalize_title(title: str) -> str:
    cleaned = re.sub(r"[^a-z0-9\s]", " ", title.lower())
    return re.sub(r"\s+", " ", cleaned).strip()


def titles_are_similar(a: str, b: str, threshold: float = 0.72) -> bool:
    na, nb = normalize_title(a), normalize_title(b)
    if not na or not nb:
        return False
    if na == nb or na in nb or nb in na:
        return True
    return SequenceMatcher(None, na, nb).ratio() >= threshold


def times_match_close(start_a: datetime, start_b: datetime, tolerance_minutes: int = 90) -> bool:
    diff_seconds = abs((start_a - start_b).total_seconds())
    return diff_seconds <= tolerance_minutes * 60


def is_duplicate_event(
    existing_title: str,
    existing_start: datetime,
    existing_urls: set[str],
    candidate_title: str,
    candidate_start: datetime,
    candidate_url: str,
) -> bool:
    if candidate_url in existing_urls:
        return True
    if times_match_close(existing_start, candidate_start) and titles_are_similar(existing_title, candidate_title):
        return True
    return False


def events_overlap(start_a: datetime, end_a: datetime, start_b: datetime, end_b: datetime) -> bool:
    return start_a < end_b and start_b < end_a


def compute_conflicts(events: list) -> dict[int, list[int]]:
    """Return mapping event_id -> list of conflicting event_ids."""
    conflicts: dict[int, list[int]] = {e.id: [] for e in events}
    active = [e for e in events if e.status != "cancelled"]
    for i in range(len(active)):
        for j in range(i + 1, len(active)):
            a, b = active[i], active[j]
            if events_overlap(a.start_time, a.end_time, b.start_time, b.end_time):
                conflicts[a.id].append(b.id)
                conflicts[b.id].append(a.id)
    return conflicts
