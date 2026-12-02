# iCalendar (RFC 5545) export of a single lesson

from datetime import timezone as dt_timezone

from django.utils.text import slugify

CRLF = "\r\n"
MAX_LINE_OCTETS = 75


def format_utc(value):
    """Aware datetime -> 'YYYYMMDDTHHMMSSZ' in UTC."""
    return value.astimezone(dt_timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def escape_text(value):
    """Escape a TEXT property value (RFC 5545, 3.3.11)."""
    value = value.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,")
    value = value.replace("\r\n", "\n").replace("\r", "\n")
    return value.replace("\n", "\\n")


def fold_line(line):
    """Split a content line into chunks of at most 75 octets; continuation lines start with a space."""
    chunks = []
    current = ""
    for char in line:
        if len((current + char).encode("utf-8")) > MAX_LINE_OCTETS:
            chunks.append(current)
            current = " "
        current += char
    chunks.append(current)
    return CRLF.join(chunks)


def lesson_to_ics(lesson, uid, now):
    """Return an iCalendar document with one VEVENT for the lesson."""
    description = f"Program: {lesson.program.title}"
    if lesson.description:
        description = f"{lesson.description}\n{description}"
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//RollCall//Lesson export//EN",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        "BEGIN:VEVENT",
        f"UID:{uid}",
        f"DTSTAMP:{format_utc(now)}",
        f"DTSTART:{format_utc(lesson.starts_at)}",
        f"DTEND:{format_utc(lesson.ends_at)}",
        f"SUMMARY:{escape_text(lesson.title)}",
        f"DESCRIPTION:{escape_text(description)}",
        "END:VEVENT",
        "END:VCALENDAR",
    ]
    return CRLF.join(fold_line(line) for line in lines) + CRLF


def ics_filename(lesson):
    """'Uvod v Python' -> 'uvod-v-python.ics'; falls back to 'lesson-<id>.ics'."""
    slug = slugify(lesson.title)
    return f"{slug or f'lesson-{lesson.id}'}.ics"
