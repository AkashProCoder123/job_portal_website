from datetime import datetime, timezone


def utc_now() -> datetime:
    """Current time in UTC, stored without timezone information."""
    return datetime.now(timezone.utc).replace(tzinfo=None)
