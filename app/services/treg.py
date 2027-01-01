import httpx
from app.config import settings


def call_treg_tool(tool_endpoint: str, payload: dict) -> dict | None:
    """Call an API tool through Treg (treg.to) single-key gateway when TREG_API_KEY is set."""
    if not settings.treg_api_key:
        return None
    url = f"{settings.treg_base_url.rstrip('/')}/{tool_endpoint.lstrip('/')}"
    try:
        with httpx.Client(timeout=15.0) as client:
            resp = client.post(
                url,
                headers={
                    "Authorization": f"Bearer {settings.treg_api_key}",
                    "Content-Type": "application/json",
                },
                json=payload,
            )
            resp.raise_for_status()
            return resp.json()
    except Exception:
        return None
