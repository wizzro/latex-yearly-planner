"""Write out/events.tex: the events of the calendars in PLANNER_ICS, for the planner of PLANNER_YEAR.

Usage: PLANNER_YEAR=2027 PLANNER_ICS="https://...ics other.ics" python3 events.py out/<planner>.tex
Needs: pip install icalendar recurring-ical-events
Times are shown in the time zone of the machine; set TZ to change it.
"""
import datetime as dt
import os
import re
import sys
import unicodedata
import urllib.request
import zoneinfo
from collections import defaultdict

import icalendar
import recurring_ical_events

WEEK_LINES = 7
MONTH_LINES = 4
# Characters per line. TeX shrinks what is still too wide.
DAY_CHARS, ALL_DAY_CHARS, WEEK_CHARS, MONTH_CHARS = 30, 24, 34, 17
MAX_LANES = 3

TEX_SPECIAL = {
    "\\": r"\textbackslash{}", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}",
    **{c: "\\" + c for c in "&%$#_{}"},
}


def clean(title):
    """Drop what the planner's font cannot show, such as emoji."""
    text = unicodedata.normalize("NFC", title).replace("\u202f", " ").replace("\u00a0", " ")
    text = "".join(" " if c.isspace() else c for c in text if c.isspace() or (c.isprintable() and (ord(c) < 0x180 or c in "‘’“”–—…•€")))
    return " ".join(text.split()) or "…"


def tex(text, limit):
    if len(text) > limit:
        text = text[:limit - 1].rstrip() + "…"
    return "".join(TEX_SPECIAL.get(c, c) for c in text)


def read(source):
    if re.match(r"(https?|webcal)://", source):
        with urllib.request.urlopen(re.sub("^webcal", "https", source), timeout=30) as response:
            return response.read()
    with open(source, "rb") as file:
        return file.read()


def time_zone():
    """The zone named by TZ, or None for the one of the machine.

    The C library silently falls back to UTC when it does not find the zone, as in a Nix shell. Python can tell.
    """
    name = os.environ.get("TZ", "").lstrip(":")
    try:
        return zoneinfo.ZoneInfo(name) if name else None
    except (zoneinfo.ZoneInfoNotFoundError, ValueError):
        sys.exit(f"events.py: unknown time zone: TZ={name}")


def span(event):
    """The start and end of an event, which has an end, a duration or neither."""
    start = event["DTSTART"].dt
    if "DTEND" in event:
        return start, event["DTEND"].dt
    if "DURATION" in event:
        return start, start + event["DURATION"].dt
    return start, start


def load(sources, year):
    """The events of each day: {date: {(start, end, title)}}, with start and end None for all-day events."""
    first, last = dt.date(year, 1, 1), dt.date(year, 12, 31)
    # The first and last weeks also show days of the neighbouring years.
    first, last = first - dt.timedelta(7), last + dt.timedelta(7)
    days, zone = defaultdict(set), time_zone()
    for number, source in enumerate(sources, 1):
        try:
            events = recurring_ical_events.of(icalendar.Calendar.from_ical(read(source))).between(first, last + dt.timedelta(1))
        except (OSError, ValueError) as error:
            # Only the number: the address of a calendar is a secret.
            sys.exit(f"events.py: calendar {number}: {type(error).__name__} {getattr(error, 'code', '')}".rstrip())
        for event in events:
            if str(event.get("STATUS", "")).upper() == "CANCELLED":
                continue
            title = clean(str(event.get("SUMMARY", "")))
            start, end = span(event)
            if not isinstance(start, dt.datetime):
                for n in range(max(1, (end - start).days)):
                    days[start + dt.timedelta(n)].add((None, None, title))
                continue
            start, end = (t.astimezone(zone).replace(tzinfo=None) for t in (start, end))
            day = start.date()
            while day == start.date() or dt.datetime.combine(day, dt.time()) < end:
                midnight = dt.datetime.combine(day, dt.time())
                minutes = lambda t: int((t - midnight).total_seconds() // 60)
                days[day].add((max(0, minutes(start)), min(24 * 60, minutes(end)), title))
                day += dt.timedelta(1)
    return {
        day: sorted(found, key=lambda e: (e[0] is not None, e[0] or 0, e[1] or 0, e[2]))
        for day, found in days.items() if first <= day <= last
    }


def label(start, title):
    return title if start is None else f"{start // 60:02}:{start % 60:02} {title}"


def day_view(events, bottom, top):
    """Events on the schedule, whose rows are half-hours from bottom o'clock to the end of the top hour."""
    out, last_row = [], (top - bottom + 1) * 2 - 1
    all_day = [title for start, _, title in events if start is None]
    if all_day:
        out.append(r"\myEventAllDay{%s}" % tex(" · ".join(all_day), ALL_DAY_CHARS))

    rows, lanes = defaultdict(list), []
    for start, end, title in events:
        if start is None:
            continue
        row = min(max(0, start // 30 - bottom * 2), last_row)
        until = min(max(row + 1, -(-end // 30) - bottom * 2), last_row + 1)
        lane = next((n for n, busy in enumerate(lanes) if busy <= row), len(lanes))
        if lane == len(lanes):
            lanes.append(0)
        lanes[lane] = until
        if lane < MAX_LANES:
            out.append(r"\myEventBar{%d}{%d}{%d}" % (row, lane, until - row))
        # The row already tells the time of an event that starts on it.
        rows[row].append(title if start == (row + bottom * 2) * 30 else label(start, title))
    for row, titles in sorted(rows.items()):
        out.append(r"\myEventRow{%d}{%d}{%s}" % (row, min(len(lanes), MAX_LANES), tex(" · ".join(titles), DAY_CHARS)))
    return out


def list_view(macro, events, lines, chars):
    shown = [label(start, title) for start, _, title in events]
    if len(shown) > lines:
        shown[lines - 1:] = [f"+{len(shown) - lines + 1}"]
    return [r"\%s{%d}{%s}" % (macro, n, tex(text, chars)) for n, text in enumerate(shown)]


def main():
    with open(sys.argv[1]) as file:
        planner = file.read()
    bottom, top = (int(re.search(r"\\newcommand\{\\myNumDaily%sHour\}\{(\d+)\}" % name, planner).group(1)) for name in ("Bottom", "Top"))
    sources = re.split(r"[\s,]+", os.environ["PLANNER_ICS"].strip(" \n\t,"))
    days = load(sources, int(os.environ["PLANNER_YEAR"]))

    with open("out/events.tex", "w", encoding="utf-8") as file:
        for day, events in sorted(days.items()):
            for view, drawn in (
                ("day", day_view(events, bottom, top)),
                ("week", list_view("myEventWeek", events, WEEK_LINES, WEEK_CHARS)),
                ("month", list_view("myEventMonth", events, MONTH_LINES, MONTH_CHARS)),
            ):
                file.write(r"\expandafter\def\csname myEvents-%s-%s\endcsname{%s}%%" % (view, day, "".join(drawn)) + "\n")
    print(f"events.py: {sum(map(len, days.values()))} events on {len(days)} days")


if __name__ == "__main__":
    main()
