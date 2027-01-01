# Event Agent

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
