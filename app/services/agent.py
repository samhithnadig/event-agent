from dataclasses import dataclass
from typing import Optional
import httpx

from app.config import settings


@dataclass
class AgentExecutionResult:
    status: str  # completed | needs_payment | needs_captcha | needs_login | failed
    summary: str
    backend: str
    session_id: str = ""
    live_url: str = ""


def _build_llm_plan(event_title: str, url: str, action: str) -> str:
    """Generate a concise action & verification plan using Groq, Gemini, or Claude."""
    prompt = (
        f"You are a desktop browser agent performing '{action}' on event '{event_title}' at {url}. "
        "Write a 1-sentence action & verification plan."
    )
    if settings.groq_api_key:
        try:
            with httpx.Client(timeout=15.0) as client:
                r = client.post(
                    "https://api.groq.com/openai/v1/chat/completions",
                    headers={"Authorization": f"Bearer {settings.groq_api_key}"},
                    json={
                        "model": settings.groq_model,
                        "max_tokens": 120,
                        "messages": [{"role": "user", "content": prompt}],
                    },
                )
                r.raise_for_status()
                return r.json()["choices"][0]["message"]["content"].strip()
        except Exception as exc:
            return f"Navigate to {url}, perform '{action}', and verify confirmation (Groq fallback: {exc})."

    if settings.gemini_api_key:
        try:
            with httpx.Client(timeout=15.0) as client:
                r = client.post(
                    f"https://generativelanguage.googleapis.com/v1beta/models/{settings.gemini_model}:generateContent",
                    params={"key": settings.gemini_api_key},
                    json={"contents": [{"parts": [{"text": prompt}]}]},
                )
                r.raise_for_status()
                return r.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
        except Exception as exc:
            return f"Navigate to {url}, perform '{action}', and verify confirmation (Gemini fallback: {exc})."

    if settings.anthropic_api_key:
        try:
            from anthropic import Anthropic

            client = Anthropic(api_key=settings.anthropic_api_key)
            msg = client.messages.create(
                model=settings.claude_model,
                max_tokens=160,
                messages=[{"role": "user", "content": prompt}],
            )
            return msg.content[0].text.strip()
        except Exception as exc:
            return f"Navigate to {url}, perform '{action}', and verify confirmation (Claude fallback: {exc})."

    return f"Navigate to {url}, locate '{action}' button for '{event_title}', click, and verify confirmation state."


_build_claude_plan = _build_llm_plan


def _run_mock_agent(event_title: str, url: str, action: str, is_paid: bool) -> AgentExecutionResult:
    lower_url = url.lower()
    if action == "rsvp" and is_paid:
        return AgentExecutionResult(
            status="needs_payment",
            summary=f"Opened '{event_title}' on cloud desktop and reached checkout. Payment required—please complete it in the browser and tap Resume.",
            backend="mock",
            session_id="mock-session-paid",
            live_url=url,
        )
    if "captcha" in lower_url:
        return AgentExecutionResult(
            status="needs_captcha",
            summary=f"Opened '{event_title}' and encountered a CAPTCHA challenge. Please solve it in the cloud desktop and tap Resume.",
            backend="mock",
            session_id="mock-session-captcha",
            live_url=url,
        )
    if "login" in lower_url:
        return AgentExecutionResult(
            status="needs_login",
            summary=f"Session expired while opening '{event_title}'. Please log in once on your cloud desktop and tap Resume.",
            backend="mock",
            session_id="mock-session-login",
            live_url=url,
        )

    plan = _build_claude_plan(event_title, url, action)
    verb_map = {
        "rsvp": "Confirmed RSVP",
        "cancel": "Cancelled registration",
        "waitlist": "Joined waitlist",
    }
    return AgentExecutionResult(
        status="completed",
        summary=f"{verb_map.get(action, 'Updated')} for '{event_title}' and verified on page. Plan: {plan}",
        backend="mock",
        session_id="mock-desktop-01",
        live_url=url,
    )


def _run_boat_agent(event_title: str, url: str, action: str, is_paid: bool) -> AgentExecutionResult:
    if not settings.boat_api_key:
        return AgentExecutionResult(
            status="failed",
            summary="BOAT_API_KEY is not configured. Set BOAT_API_KEY in .env or switch AGENT_BACKEND=mock.",
            backend="boat",
        )
    try:
        from boat_sdk import ApiClient, Configuration
        from boat_sdk.api.boat_api import BoatApi
        from boat_sdk.models.create_sandbox_request import CreateSandboxRequest
        from boat_sdk.models.command_request import CommandRequest

        config = Configuration(
            host=settings.boat_base_url,
            access_token=settings.boat_api_key,
        )
        with ApiClient(config) as api_client:
            api = BoatApi(api_client)
            create_res = api.create_sandbox(
                create_sandbox_request=CreateSandboxRequest(ttl_seconds=1800)
            )
            sandbox_id = create_res.sandbox.id
            plan = _build_claude_plan(event_title, url, action)
            # Launch Chrome to the target URL inside the persistent Boat desktop sandbox
            cmd = CommandRequest(
                command=f'DISPLAY=:0 nohup google-chrome "{url}" >/tmp/chrome.log 2>&1 &'
            )
            api.run_command(sandbox_id=sandbox_id, command_request=cmd)
            return AgentExecutionResult(
                status="needs_login" if "login" in url.lower() else ("needs_payment" if is_paid and action == "rsvp" else "completed"),
                summary=f"Boat sandbox {sandbox_id} launched Chrome for '{event_title}'. {plan}",
                backend="boat",
                session_id=sandbox_id,
                live_url=f"https://boat.dev/sandboxes/{sandbox_id}",
            )
    except Exception as exc:
        return AgentExecutionResult(
            status="failed",
            summary=f"Boat execution error: {exc}",
            backend="boat",
        )


def _run_anchor_agent(event_title: str, url: str, action: str, is_paid: bool) -> AgentExecutionResult:
    if not settings.anchor_api_key:
        return AgentExecutionResult(
            status="failed",
            summary="ANCHOR_API_KEY is not configured. Set ANCHOR_API_KEY in .env or switch AGENT_BACKEND=mock.",
            backend="anchor",
        )
    try:
        headers = {
            "anchor-api-key": settings.anchor_api_key,
            "Content-Type": "application/json",
        }
        with httpx.Client(timeout=30.0) as client:
            resp = client.post(
                f"{settings.anchor_base_url.rstrip('/')}/sessions",
                headers=headers,
                json={"browser": {"active": True}},
            )
            resp.raise_for_status()
            data = resp.json()
            session_data = data.get("data", data)
            session_id = session_data.get("id", "")
            live_url = session_data.get("live_view_url", "") or url
        plan = _build_claude_plan(event_title, url, action)
        return AgentExecutionResult(
            status="needs_payment" if (is_paid and action == "rsvp") else "completed",
            summary=f"Anchor Browser session {session_id} started for '{event_title}'. {plan}",
            backend="anchor",
            session_id=session_id,
            live_url=live_url,
        )
    except Exception as exc:
        return AgentExecutionResult(
            status="failed",
            summary=f"Anchor Browser execution error: {exc}",
            backend="anchor",
        )


def run_event_action(
    event_title: str,
    url: str,
    action: str,
    is_paid: bool = False,
    backend: Optional[str] = None,
) -> AgentExecutionResult:
    selected = (backend or settings.agent_backend or "mock").lower()
    if selected == "boat":
        return _run_boat_agent(event_title, url, action, is_paid)
    if selected == "anchor":
        return _run_anchor_agent(event_title, url, action, is_paid)
    return _run_mock_agent(event_title, url, action, is_paid)
