from datetime import datetime, timedelta
import html
import json
import re
from typing import Optional
import httpx

from app.services.dedup import detect_platform


def _extract_meta(page: str, prop: str) -> str:
    patterns = [
        rf'<meta[^>]+property=["\']{re.escape(prop)}["\'][^>]+content=["\']([^"\']+)["\']',
        rf'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']{re.escape(prop)}["\']',
        rf'<meta[^>]+name=["\']{re.escape(prop)}["\'][^>]+content=["\']([^"\']+)["\']',
    ]
    for pattern in patterns:
        match = re.search(pattern, page, flags=re.IGNORECASE)
        if match:
            return html.unescape(match.group(1)).strip()
    return ""


def _parse_iso(value: str) -> Optional[datetime]:
    if not value:
        return None
    try:
        cleaned = value.strip().replace("Z", "+00:00")
        return datetime.fromisoformat(cleaned).replace(tzinfo=None)
    except Exception:
        return None


def _extract_json_ld_event(page: str) -> dict:
    blocks = re.findall(
        r'<script[^>]+type=["\']application/ld\+json["\'][^>]*>(.*?)</script>',
        page,
        flags=re.IGNORECASE | re.DOTALL,
    )
    for raw in blocks:
        try:
            data = json.loads(raw.strip())
        except Exception:
            continue
        items = data if isinstance(data, list) else [data]
        for item in items:
            if not isinstance(item, dict):
                continue
            graph = item.get("@graph")
            if isinstance(graph, list):
                items.extend([g for g in graph if isinstance(g, dict)])
            typ = item.get("@type", "")
            if typ == "Event" or (isinstance(typ, list) and "Event" in typ):
                return item
    return {}


def scrape_event_metadata(url: str) -> dict:
    """Fetch basic Event metadata from OpenGraph / JSON-LD with graceful fallback."""
    platform = detect_platform(url)
    fallback_start = datetime.utcnow().replace(minute=0, second=0, microsecond=0) + timedelta(days=2)
    result = {
        "url": url,
        "platform": platform,
        "title": "",
        "description": "",
        "location": "",
        "start_time": fallback_start,
        "end_time": fallback_start + timedelta(hours=2),
        "is_paid": False,
    }

    try:
        with httpx.Client(timeout=10.0, follow_redirects=True, headers={"User-Agent": "EventAgent/0.1"}) as client:
            resp = client.get(url)
            resp.raise_for_status()
            page = resp.text
    except Exception:
        # Fallback to slug-derived title so the user can still import any URL
        slug = url.rstrip("/").split("/")[-1].split("?")[0]
        result["title"] = slug.replace("-", " ").replace("_", " ").title() or "Untitled Event"
        return result

    ld = _extract_json_ld_event(page)
    if ld:
        result["title"] = str(ld.get("name", "")).strip()
        result["description"] = str(ld.get("description", "")).strip()[:500]
        loc = ld.get("location")
        if isinstance(loc, dict):
            result["location"] = str(loc.get("name") or loc.get("address", "")).strip()
        elif isinstance(loc, str):
            result["location"] = loc.strip()
        st = _parse_iso(str(ld.get("startDate", "")))
        en = _parse_iso(str(ld.get("endDate", "")))
        if st:
            result["start_time"] = st
            result["end_time"] = en if en and en > st else st + timedelta(hours=2)
        offers = ld.get("offers")
        if isinstance(offers, dict):
            price = str(offers.get("price", "0")).strip()
            result["is_paid"] = price not in ("", "0", "0.0", "0.00")

    if not result["title"]:
        result["title"] = _extract_meta(page, "og:title")
    if not result["title"]:
        m = re.search(r"<title[^>]*>(.*?)</title>", page, flags=re.IGNORECASE | re.DOTALL)
        if m:
            result["title"] = html.unescape(re.sub(r"\s+", " ", m.group(1))).strip()
    if not result["description"]:
        result["description"] = _extract_meta(page, "og:description") or _extract_meta(page, "description")

    return result
