from __future__ import annotations

from datetime import datetime, time
from zoneinfo import ZoneInfo


class MarketClock:
    def __init__(
        self,
        timezone_name: str,
        open_time_text: str,
        close_time_text: str,
        entry_cutoff_text: str | None = None,
        force_flat_text: str | None = None,
    ) -> None:
        self.timezone = ZoneInfo(timezone_name)
        self.open_time = self._parse_clock(open_time_text)
        self.close_time = self._parse_clock(close_time_text)
        self.entry_cutoff_time = self._parse_clock(entry_cutoff_text) if entry_cutoff_text else None
        self.force_flat_time = self._parse_clock(force_flat_text) if force_flat_text else None

    @staticmethod
    def _parse_clock(value: str) -> time:
        hour_text, minute_text = value.split(":", 1)
        return time(hour=int(hour_text), minute=int(minute_text))

    def now_market_time(self) -> datetime:
        return datetime.now(self.timezone)

    def is_market_open(self, current_time: datetime | None = None) -> bool:
        if current_time is None:
            current_time = self.now_market_time()
        local_time = current_time.astimezone(self.timezone)
        if local_time.weekday() >= 5:
            return False
        current_clock = local_time.time().replace(second=0, microsecond=0)
        return self.open_time <= current_clock < self.close_time

    def is_past_entry_cutoff(self, current_time: datetime | None = None) -> bool:
        if self.entry_cutoff_time is None:
            return False
        if current_time is None:
            current_time = self.now_market_time()
        local_time = current_time.astimezone(self.timezone)
        current_clock = local_time.time().replace(second=0, microsecond=0)
        return current_clock >= self.entry_cutoff_time

    def is_past_force_flat(self, current_time: datetime | None = None) -> bool:
        if self.force_flat_time is None:
            return False
        if current_time is None:
            current_time = self.now_market_time()
        local_time = current_time.astimezone(self.timezone)
        current_clock = local_time.time().replace(second=0, microsecond=0)
        return current_clock >= self.force_flat_time
