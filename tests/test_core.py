from datetime import datetime, timedelta
from app.services.dedup import detect_platform, is_duplicate_event, events_overlap, compute_conflicts


def test_detect_platform():
    assert detect_platform("https://lu.ma/my-event") == "luma"
    assert detect_platform("https://www.meetup.com/group/events/123") == "meetup"
    assert detect_platform("https://www.eventbrite.com/e/demo-123") == "eventbrite"
    assert detect_platform("https://example.com/party") == "other"


def test_duplicate_detection():
    t = datetime(2027, 1, 5, 18, 0)
    assert is_duplicate_event(
        "AI Builders Demo Night",
        t,
        {"https://lu.ma/ai-demo"},
        "AI Builders Demo Night (Meetup)",
        t + timedelta(minutes=25),
        "https://www.meetup.com/sf-ai/events/demo",
    )
    assert not is_duplicate_event(
        "AI Builders Demo Night",
        t,
        {"https://lu.ma/ai-demo"},
        "Founders Dinner",
        t + timedelta(days=1),
        "https://lu.ma/founders-dinner",
    )


def test_overlap_and_conflicts():
    t = datetime(2027, 1, 5, 18, 0)
    assert events_overlap(t, t + timedelta(hours=2), t + timedelta(hours=1), t + timedelta(hours=3))
    assert not events_overlap(t, t + timedelta(hours=1), t + timedelta(hours=1), t + timedelta(hours=2))
