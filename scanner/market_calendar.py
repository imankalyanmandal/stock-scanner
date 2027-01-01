"""Trading calendar: which session the latest data should be for.

NSE by default; `market.timezone` and `market.data_ready_hour` switch it to another exchange.
"""
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

IST = timezone(timedelta(hours=5, minutes=30))
DATA_READY = time(16, 0)   # after this (IST) today's session counts as complete


def is_trading_day(d: date, holidays: set[str]) -> bool:
    return d.weekday() < 5 and d.isoformat() not in holidays


def expected_session(cfg: dict, now: datetime | None = None) -> date:
    """Latest session that should be complete at `now`, on the exchange's clock."""
    mk = cfg["market"]
    tz = ZoneInfo(mk["timezone"]) if mk.get("timezone") else IST
    ready = time(int(mk["data_ready_hour"]), 0) if mk.get("data_ready_hour") else DATA_READY
    now = (now or datetime.now(tz)).astimezone(tz)
    holidays = {str(h) for h in cfg["market"].get("holidays", [])}
    d = now.date() if now.time() >= ready else now.date() - timedelta(days=1)
    while not is_trading_day(d, holidays):
        d -= timedelta(days=1)
    return d
