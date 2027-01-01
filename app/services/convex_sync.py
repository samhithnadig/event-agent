import httpx
from app.config import settings


def sync_to_convex(function_path: str, args: dict) -> bool:
    """Push real-time event/run mutations to Convex HTTP API when CONVEX_URL is set."""
    if not settings.convex_url:
        return False
    url = f"{settings.convex_url.rstrip('/')}/api/mutation"
    try:
        with httpx.Client(timeout=5.0) as client:
            resp = client.post(url, json={"path": function_path, "args": args})
            return resp.status_code == 200
    except Exception:
        return False
