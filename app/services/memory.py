from app.config import settings


def remember_event_action(user_id: str, event_title: str, action: str, status: str, location: str = "") -> bool:
    """Persist user event preferences & RSVP history into Supermemory when configured."""
    if not settings.supermemory_api_key:
        return False
    try:
        from supermemory import Supermemory

        client = Supermemory(api_key=settings.supermemory_api_key)
        note = f"User performed '{action}' ({status}) on event '{event_title}'"
        if location:
            note += f" at {location}"
        client.add(user_id, content=note)
        return True
    except Exception:
        return False


def get_user_event_context(user_id: str, query: str) -> list[str]:
    """Search Supermemory for relevant event preferences/history."""
    if not settings.supermemory_api_key:
        return []
    try:
        from supermemory import Supermemory

        client = Supermemory(api_key=settings.supermemory_api_key)
        resp = client.search(user_id, query=query, limit=5)
        return [getattr(r, "memory", None) or getattr(r, "chunk", "") for r in resp.results]
    except Exception:
        return []
