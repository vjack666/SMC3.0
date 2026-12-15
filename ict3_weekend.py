"""The automatic ICT 3.0 rest period in mainland Ecuador (UTC-05:00)."""

from datetime import datetime, timedelta, timezone


ECUADOR = timezone(timedelta(hours=-5), "America/Guayaquil")


def weekend_period(now: datetime | None = None) -> str | None:
    """Return the local Friday date identifying the current rest period."""
    if now is None:
        now = datetime.now(timezone.utc)
    if now.utcoffset() is None:
        raise ValueError("El reloj de ICT 3.0 requiere una fecha con zona horaria.")
    local = now.astimezone(ECUADOR)
    weekday = local.weekday()
    if weekday >= 5 or (weekday == 4 and local.hour >= 15):
        return (local.date() - timedelta(days=weekday - 4)).isoformat()
    return None
