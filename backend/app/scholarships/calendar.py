"""Deadline reminders (F05) and calendar export (F07)."""

from __future__ import annotations

from datetime import UTC, datetime, time, timedelta
from zoneinfo import ZoneInfo

from app.scholarships.models import Reminder, Scholarship

REMINDER_OFFSETS = {"J-30": 30, "J-7": 7, "J-1": 1}
REMINDER_HOUR = time(9, 0)


def reminder_schedule(deadline: datetime, student_timezone: str, now: datetime) -> list[Reminder]:
    """Reminders at 09:00 in the student's time zone, 30, 7 and 1 days before the deadline day.

    The deadline day is the calendar day of the deadline *in the student's time zone*,
    so a deadline at 23:59 in Paris is still the right day for a student in Cotonou.
    Reminders already in the past are skipped.
    """
    tz = ZoneInfo(student_timezone)
    deadline_day = deadline.astimezone(tz).date()
    schedule = []
    for label, days in REMINDER_OFFSETS.items():
        send_at = datetime.combine(deadline_day - timedelta(days=days), REMINDER_HOUR, tzinfo=tz)
        if send_at > now:
            schedule.append(Reminder(label=label, send_at=send_at))
    return schedule


def _escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def _fold(line: str) -> str:
    """RFC 5545: lines longer than 75 octets are folded with CRLF + space."""
    raw = line.encode("utf-8")
    if len(raw) <= 75:
        return line
    parts, chunk = [], b""
    for char in line:
        encoded = char.encode("utf-8")
        if len(chunk) + len(encoded) > (75 if not parts else 74):
            parts.append(chunk.decode("utf-8"))
            chunk = b""
        chunk += encoded
    parts.append(chunk.decode("utf-8"))
    return "\r\n ".join(parts)


def to_ics(scholarship: Scholarship, now: datetime) -> str:
    """One VEVENT at the deadline, with alarms 30, 7 and 1 days before."""
    if scholarship.deadline is None:
        raise ValueError("A scholarship without deadline cannot be exported")
    fmt = "%Y%m%dT%H%M%SZ"
    deadline = scholarship.deadline.astimezone(UTC)
    description = f"Date limite de candidature. Source officielle : {scholarship.official_url}"
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Scholarship Radar//FR",
        "CALSCALE:GREGORIAN",
        "BEGIN:VEVENT",
        f"UID:{scholarship.id}@scholarship-radar",
        f"DTSTAMP:{now.astimezone(UTC).strftime(fmt)}",
        f"DTSTART:{deadline.strftime(fmt)}",
        f"DTEND:{(deadline + timedelta(minutes=30)).strftime(fmt)}",
        f"SUMMARY:{_escape('Date limite : ' + scholarship.name)}",
        f"DESCRIPTION:{_escape(description)}",
    ]
    if scholarship.official_url is not None:
        lines.append(f"URL:{scholarship.official_url}")
    for label, days in REMINDER_OFFSETS.items():
        lines += [
            "BEGIN:VALARM",
            "ACTION:DISPLAY",
            f"DESCRIPTION:{_escape(label + ' : ' + scholarship.name)}",
            f"TRIGGER:-P{days}D",
            "END:VALARM",
        ]
    lines += ["END:VEVENT", "END:VCALENDAR"]
    return "\r\n".join(_fold(line) for line in lines) + "\r\n"
