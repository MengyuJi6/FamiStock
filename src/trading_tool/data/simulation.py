from __future__ import annotations

from datetime import datetime, timedelta, timezone
from math import sin

from trading_tool.models import Bar


def generate_sample_bars(symbol: str, count: int) -> list[Bar]:
    """Create deterministic fake bars so the app can run before broker setup."""
    now = datetime.now(timezone.utc)
    base_price = {
        "AAPL": 190.0,
        "MSFT": 420.0,
        "NVDA": 115.0,
    }.get(symbol, 100.0)
    bars: list[Bar] = []
    for index in range(count):
        offset = count - index
        ts = now - timedelta(minutes=offset)
        regime = 1 if (index // 30) % 2 == 0 else -1
        drift = regime * index * 0.05
        wave = sin(index / 3) * 3.5
        close = round(base_price + drift + wave, 2)
        open_price = round(close - 0.3, 2)
        high = round(close + 1.4, 2)
        low = round(close - 1.7, 2)
        volume = 1_000_000 + (index * 1000)
        bars.append(
            Bar(
                timestamp=ts,
                open=open_price,
                high=high,
                low=low,
                close=close,
                volume=volume,
            )
        )
    return bars
