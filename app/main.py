from datetime import datetime, timedelta
from pathlib import Path
from typing import Literal, Optional

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session, selectinload

from app.config import settings
from app.db import AgentRun, Event, EventSource, SessionLocal, get_db, init_db
from app.services.agent import run_event_action
from app.services.convex_sync import sync_to_convex
from app.services.dedup import compute_conflicts, detect_platform, is_duplicate_event
from app.services.memory import remember_event_action
from app.services.scraper import scrape_event_metadata

if settings.sentry_dsn:
    import sentry_sdk
    sentry_sdk.init(dsn=settings.sentry_dsn, traces_sample_rate=0.2)

STATIC_DIR = Path(__file__).resolve().parent.parent / "static"

app = FastAPI(title="Event Agent", version="0.1.0")
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


class EventCreate(BaseModel):
    title: str = Field(min_length=2, max_length=255)
    url: str = Field(min_length=5, max_length=512)
    start_time: datetime
    end_time: Optional[datetime] = None
    location: str = ""
    description: str = ""
    is_paid: bool = False


class EventActionRequest(BaseModel):
    action: Literal["rsvp", "cancel", "waitlist"]
    backend: Optional[Literal["mock", "boat", "anchor"]] = None


class ImportUrlRequest(BaseModel):
    url: str = Field(min_length=8, max_length=512)


def _serialize_event(ev: Event, conflict_ids: list[int]) -> dict:
    latest = ev.runs[0] if ev.runs else None
    return {
        "id": ev.id,
        "title": ev.title,
        "description": ev.description,
        "start_time": ev.start_time.isoformat(),
        "end_time": ev.end_time.isoformat(),
        "location": ev.location,
        "status": ev.status,
        "is_paid": ev.is_paid,
        "primary_url": ev.primary_url,
        "primary_platform": ev.primary_platform,
        "sources": [
            {
                "id": s.id,
                "platform": s.platform,
                "url": s.url,
                "external_title": s.external_title,
            }
            for s in ev.sources
        ],
        "conflict_ids": conflict_ids,
        "latest_run": (
            {
                "id": latest.id,
                "action": latest.action,
                "backend": latest.backend,
                "status": latest.status,
                "summary": latest.summary,
                "session_id": latest.session_id,
                "live_url": latest.live_url,
                "created_at": latest.created_at.isoformat(),
            }
            if latest
            else None
        ),
    }


def _seed_if_empty() -> None:
    with SessionLocal() as db:
        if db.query(Event).count() > 0:
            return
        base = datetime.utcnow().replace(minute=0, second=0, microsecond=0) + timedelta(days=2, hours=1)
        e1 = Event(
            title="AI Builders Demo Night",
            description="Lightning demos from local agent builders.",
            start_time=base,
            end_time=base + timedelta(hours=2),
            location="SoMa Hub, SF",
            status="saved",
            is_paid=False,
            primary_url="https://lu.ma/ai-builders-demo-night",
            primary_platform="luma",
        )
        e1.sources = [
            EventSource(
                platform="luma",
                url="https://lu.ma/ai-builders-demo-night",
                external_title="AI Builders Demo Night",
            ),
            EventSource(
                platform="meetup",
                url="https://www.meetup.com/sf-ai-builders/events/demo-night",
                external_title="AI Builders Demo Night (Meetup)",
            ),
        ]
        e2 = Event(
            title="Cloud Run & FastAPI Workshop",
            description="Hands-on deployment session. Overlaps with Demo Night.",
            start_time=base + timedelta(hours=1),
            end_time=base + timedelta(hours=3),
            location="Downtown Tech Loft",
            status="rsvped",
            is_paid=False,
            primary_url="https://www.eventbrite.com/e/cloud-run-fastapi-workshop",
            primary_platform="eventbrite",
        )
        e2.sources = [
            EventSource(
                platform="eventbrite",
                url="https://www.eventbrite.com/e/cloud-run-fastapi-workshop",
                external_title="Cloud Run & FastAPI Workshop",
            )
        ]
        e3 = Event(
            title="Founders Dinner — Paid Ticket",
            description="Small-group dinner to test human-in-the-loop payment pause.",
            start_time=base + timedelta(days=1, hours=2),
            end_time=base + timedelta(days=1, hours=4),
            location="Mission Bistro",
            status="saved",
            is_paid=True,
            primary_url="https://lu.ma/founders-dinner-paid",
            primary_platform="luma",
        )
        e3.sources = [
            EventSource(
                platform="luma",
                url="https://lu.ma/founders-dinner-paid",
                external_title="Founders Dinner — Paid Ticket",
            )
        ]
        db.add_all([e1, e2, e3])
        db.commit()


@app.on_event("startup")
def on_startup() -> None:
    init_db()
    _seed_if_empty()


@app.get("/")
def root():
    return FileResponse(str(STATIC_DIR / "index.html"))


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "backend": settings.agent_backend,
        "has_anchor_key": bool(settings.anchor_api_key),
        "has_anthropic_key": bool(settings.anthropic_api_key),
        "has_convex_url": bool(settings.convex_url),
        "has_sentry_dsn": bool(settings.sentry_dsn),
        "has_supermemory_key": bool(settings.supermemory_api_key),
        "has_treg_key": bool(settings.treg_api_key),
        "database_type": "postgres" if settings.database_url.startswith("postgres") else "sqlite",
    }


@app.get("/api/events")
def list_events(db: Session = Depends(get_db)):
    events = (
        db.query(Event)
        .options(selectinload(Event.sources), selectinload(Event.runs))
        .order_by(Event.start_time.asc())
        .all()
    )
    conflicts = compute_conflicts(events)
    return {
        "events": [_serialize_event(e, conflicts.get(e.id, [])) for e in events],
        "conflict_count": sum(1 for v in conflicts.values() if v) // 2,
        "merged_source_count": sum(max(0, len(e.sources) - 1) for e in events),
    }


@app.post("/api/events")
def create_or_merge_event(payload: EventCreate, db: Session = Depends(get_db)):
    start_dt = payload.start_time.replace(tzinfo=None)
    end_dt = (payload.end_time.replace(tzinfo=None) if payload.end_time else start_dt + timedelta(hours=2))
    if end_dt <= start_dt:
        end_dt = start_dt + timedelta(hours=2)

    platform = detect_platform(payload.url)
    existing_events = db.query(Event).options(selectinload(Event.sources)).all()

    for ev in existing_events:
        urls = {ev.primary_url, *(s.url for s in ev.sources)}
        if is_duplicate_event(ev.title, ev.start_time, urls, payload.title, start_dt, payload.url):
            if payload.url not in {s.url for s in ev.sources}:
                ev.sources.append(
                    EventSource(platform=platform, url=payload.url, external_title=payload.title)
                )
                db.commit()
                db.refresh(ev)
            return {"merged": True, "event_id": ev.id, "message": f"Merged into '{ev.title}'"}

    new_ev = Event(
        title=payload.title,
        description=payload.description,
        start_time=start_dt,
        end_time=end_dt,
        location=payload.location,
        status="saved",
        is_paid=payload.is_paid,
        primary_url=payload.url,
        primary_platform=platform,
        sources=[EventSource(platform=platform, url=payload.url, external_title=payload.title)],
    )
    db.add(new_ev)
    db.commit()
    db.refresh(new_ev)
    return {"merged": False, "event_id": new_ev.id, "message": f"Added '{new_ev.title}'"}


@app.post("/api/events/{event_id}/action")
def trigger_action(event_id: int, req: EventActionRequest, db: Session = Depends(get_db)):
    ev = db.query(Event).filter(Event.id == event_id).first()
    if not ev:
        raise HTTPException(status_code=404, detail="Event not found")

    result = run_event_action(
        event_title=ev.title,
        url=ev.primary_url,
        action=req.action,
        is_paid=ev.is_paid,
        backend=req.backend,
    )

    run = AgentRun(
        event_id=ev.id,
        action=req.action,
        backend=result.backend,
        status=result.status,
        summary=result.summary,
        session_id=result.session_id,
        live_url=result.live_url,
    )
    db.add(run)

    if result.status == "completed":
        status_map = {"rsvp": "rsvped", "cancel": "cancelled", "waitlist": "waitlist"}
        ev.status = status_map[req.action]

    db.commit()
    db.refresh(run)
    sync_to_convex(
        "runs:record",
        {
            "runId": run.id,
            "eventId": ev.id,
            "eventTitle": ev.title,
            "action": run.action,
            "backend": run.backend,
            "status": run.status,
            "summary": run.summary,
        },
    )
    remember_event_action("default-user", ev.title, run.action, run.status, ev.location or "")
    return {
        "run_id": run.id,
        "status": run.status,
        "backend": run.backend,
        "summary": run.summary,
        "live_url": run.live_url,
        "event_status": ev.status,
    }


@app.post("/api/runs/{run_id}/resume")
def resume_run(run_id: int, db: Session = Depends(get_db)):
    run = db.query(AgentRun).filter(AgentRun.id == run_id).first()
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")
    ev = db.query(Event).filter(Event.id == run.event_id).first()
    if not ev:
        raise HTTPException(status_code=404, detail="Event not found")

    run.status = "completed"
    run.summary = f"Resumed after user completed step and verified '{run.action}' on '{ev.title}'."
    if run.action == "rsvp":
        ev.status = "rsvped"
    elif run.action == "cancel":
        ev.status = "cancelled"
    elif run.action == "waitlist":
        ev.status = "waitlist"
    db.commit()
    return {"run_id": run.id, "status": run.status, "event_status": ev.status, "summary": run.summary}


@app.post("/api/events/import-url")
def import_event_url(req: ImportUrlRequest, db: Session = Depends(get_db)):
    meta = scrape_event_metadata(req.url)
    payload = EventCreate(
        title=meta["title"] or "Untitled Event",
        url=meta["url"],
        start_time=meta["start_time"],
        end_time=meta["end_time"],
        location=meta["location"],
        description=meta["description"],
        is_paid=meta["is_paid"],
    )
    res = create_or_merge_event(payload, db)
    res["scraped"] = {
        "title": payload.title,
        "platform": meta["platform"],
        "location": payload.location,
        "is_paid": payload.is_paid,
    }
    return res


@app.delete("/api/events/{event_id}")
def delete_event(event_id: int, db: Session = Depends(get_db)):
    ev = db.query(Event).filter(Event.id == event_id).first()
    if not ev:
        raise HTTPException(status_code=404, detail="Event not found")
    db.delete(ev)
    db.commit()
    return {"deleted": True, "event_id": event_id}


@app.get("/api/runs")
def list_runs(limit: int = 20, db: Session = Depends(get_db)):
    runs = (
        db.query(AgentRun)
        .options(selectinload(AgentRun.event))
        .order_by(AgentRun.created_at.desc())
        .limit(min(limit, 100))
        .all()
    )
    return {
        "runs": [
            {
                "id": r.id,
                "event_id": r.event_id,
                "event_title": r.event.title if r.event else "",
                "action": r.action,
                "backend": r.backend,
                "status": r.status,
                "summary": r.summary,
                "live_url": r.live_url,
                "created_at": r.created_at.isoformat(),
            }
            for r in runs
        ]
    }
