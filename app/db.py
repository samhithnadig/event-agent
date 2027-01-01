from datetime import datetime, timezone
from typing import Optional
from sqlalchemy import create_engine, String, DateTime, Text, ForeignKey, Boolean
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, sessionmaker

from app.config import settings

connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}
engine = create_engine(settings.database_url, connect_args=connect_args, future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Base(DeclarativeBase):
    pass


class Event(Base):
    __tablename__ = "events"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, default="")
    start_time: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    end_time: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    location: Mapped[Optional[str]] = mapped_column(String(255), default="")
    status: Mapped[str] = mapped_column(String(32), default="saved")  # saved | rsvped | waitlist | cancelled
    is_paid: Mapped[bool] = mapped_column(Boolean, default=False)
    primary_url: Mapped[str] = mapped_column(String(512), nullable=False)
    primary_platform: Mapped[str] = mapped_column(String(32), default="other")  # luma | meetup | eventbrite | other
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    sources: Mapped[list["EventSource"]] = relationship(
        back_populates="event", cascade="all, delete-orphan"
    )
    runs: Mapped[list["AgentRun"]] = relationship(
        back_populates="event", cascade="all, delete-orphan", order_by="AgentRun.created_at.desc()"
    )


class EventSource(Base):
    __tablename__ = "event_sources"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    event_id: Mapped[int] = mapped_column(ForeignKey("events.id", ondelete="CASCADE"), nullable=False)
    platform: Mapped[str] = mapped_column(String(32), nullable=False)
    url: Mapped[str] = mapped_column(String(512), nullable=False)
    external_title: Mapped[Optional[str]] = mapped_column(String(255), default="")
    added_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    event: Mapped["Event"] = relationship(back_populates="sources")


class AgentRun(Base):
    __tablename__ = "agent_runs"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    event_id: Mapped[int] = mapped_column(ForeignKey("events.id", ondelete="CASCADE"), nullable=False)
    action: Mapped[str] = mapped_column(String(32), nullable=False)  # rsvp | cancel | waitlist
    backend: Mapped[str] = mapped_column(String(32), default="mock")  # mock | boat | anchor
    status: Mapped[str] = mapped_column(String(32), default="queued")
    # status: queued | running | completed | needs_payment | needs_captcha | needs_login | failed
    summary: Mapped[Optional[str]] = mapped_column(Text, default="")
    session_id: Mapped[Optional[str]] = mapped_column(String(255), default="")
    live_url: Mapped[Optional[str]] = mapped_column(String(512), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)

    event: Mapped["Event"] = relationship(back_populates="runs")


def init_db() -> None:
    Base.metadata.create_all(bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
