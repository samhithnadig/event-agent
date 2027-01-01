# Catch-Up

Live URL: https://successful-lapwing-835.convex.site

BuildBreak Week 3 hackathon project: puts all your Luma, Meetup, and Eventbrite events (and any event link) in one list, merges duplicates, and flags double-bookings. Tap RSVP, cancel, or join waitlist, and an agent goes to the event's own site to do it for you.

## Stack
- **Backend**: Python, FastAPI, SQLAlchemy (Postgres on Cloud Run, SQLite locally)
- **AI & Browser Infrastructure**: Claude (`anthropic`), Boat (`boat-sdk` persistent cloud desktop), Anchor Browser (cloud browser credits)
- **Deploy**: Dockerfile ready for Google Cloud Run

## Quick Start
```bash
cp .env.example .env
pip install -r requirements.txt
uvicorn app.main:app --reload
```
Open `http://localhost:8000`.

## Backends
Set `AGENT_BACKEND` in `.env` or switch live in the UI:
- `mock` — local demo mode with human-in-the-loop pause simulation (`needs_payment`, `needs_captcha`, `needs_login`)
- `boat` — uses `BOAT_API_KEY` + `boat-sdk` to launch Chrome in a persistent Boat desktop sandbox
- `anchor` — uses `ANCHOR_API_KEY` + Anchor Browser REST API

## API Endpoints
- `GET /api/health` — status & configured API keys
- `GET /api/events` — unified events with merged `sources`, `conflict_ids`, and `latest_run`
- `POST /api/events` — add or auto-merge a duplicate event
- `POST /api/events/import-url` — scrape OpenGraph / JSON-LD metadata from any event URL and add/merge
- `DELETE /api/events/{event_id}` — remove an event
- `POST /api/events/{event_id}/action` — trigger `rsvp`, `cancel`, or `waitlist` (`mock` | `boat` | `anchor`)
- `POST /api/runs/{run_id}/resume` — resume a paused human-in-the-loop run
- `GET /api/runs` — recent agent run history

## Deploy to Cloud Run
```bash
gcloud run deploy event-agent \
  --source . \
  --region us-central1 \
  --allow-unauthenticated \
  --set-env-vars="AGENT_BACKEND=boat,DATABASE_URL=postgresql+psycopg://..."
```
