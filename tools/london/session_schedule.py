"""Market-local timing for ICT3 capture and independently verified reading."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

LONDON_TZ = "Europe/London"
NEW_YORK_TZ = "America/New_York"
GUAYAQUIL_TZ = "America/Guayaquil"
PHASES = ("capture", "read")


@dataclass(frozen=True)
class SessionWindow:
    name: str
    timezone: str
    cutoff_time: time
    capture_time: time
    read_time: time
    report_base: str
    latest_filename: str = "latest.json"

    @property
    def latest_path(self) -> str:
        return f"{self.report_base}/{self.latest_filename}"

    def market_date(self, now: datetime) -> date:
        if now.utcoffset() is None:
            raise ValueError("an aware datetime is required")
        return now.astimezone(ZoneInfo(self.timezone)).date()

    @staticmethod
    def is_weekday(market_date: date) -> bool:
        return market_date.weekday() < 5

    def cutoff(self, market_date: date) -> datetime:
        return datetime.combine(market_date, self.cutoff_time, ZoneInfo(self.timezone))

    def capture_at(self, market_date: date) -> datetime:
        return datetime.combine(market_date, self.capture_time, ZoneInfo(self.timezone))

    def read_at(self, market_date: date) -> datetime:
        return datetime.combine(market_date, self.read_time, ZoneInfo(self.timezone))

    def is_due(self, phase: str, now: datetime) -> bool:
        day = self.market_date(now)
        if not self.is_weekday(day):
            return False
        start, end = self.phase_bounds(phase, day)
        return start <= now < end

    def phase_bounds(self, phase: str, day: date) -> tuple[datetime, datetime]:
        if phase == "capture":
            return self.capture_at(day), self.read_at(day)
        if phase == "read":
            start = self.read_at(day)
            return start, start + timedelta(minutes=1)
        raise ValueError(f"unknown phase: {phase!r}")


SESSIONS = {
    session.name: session
    for session in (
        SessionWindow("london_0815", LONDON_TZ, time(8, 15), time(8, 20), time(8, 40),
                      "reports/ict3_london"),
        SessionWindow("london_0830", LONDON_TZ, time(8, 30), time(8, 35), time(8, 40),
                      "reports/ict3_london", "latest_0830.json"),
        SessionWindow("newyork_0815", NEW_YORK_TZ, time(8, 15), time(8, 16), time(8, 30),
                      "reports/ict3_newyork"),
    )
}


def describe_phase(window: SessionWindow, phase: str, day: date) -> dict:
    instant, _ = window.phase_bounds(phase, day)
    return {
        "market": instant.isoformat(),
        "utc": instant.astimezone(timezone.utc).isoformat(),
        "guayaquil": instant.astimezone(ZoneInfo(GUAYAQUIL_TZ)).isoformat(),
    }


def windows_task_plan(year: int) -> list[dict]:
    # Windows fires at the possible UTC times. The dispatcher consults the
    # market's IANA clock again before acting, including during DST mismatch weeks.
    days = (date(year, 1, 15), date(year, 7, 15))
    plan = []
    for window in SESSIONS.values():
        for phase in PHASES:
            utc_times = {
                window.phase_bounds(phase, day)[0].astimezone(timezone.utc).strftime("%H:%M")
                for day in days
            }
            plan.append({
                "session": window.name,
                "phase": phase,
                "utc_times": sorted(utc_times),
                "examples": [describe_phase(window, phase, day) for day in days],
            })
    return plan


if __name__ == "__main__":
    print(json.dumps(windows_task_plan(datetime.now(timezone.utc).year)))
