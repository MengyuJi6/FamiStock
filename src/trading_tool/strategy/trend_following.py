from __future__ import annotations

from statistics import mean, pstdev

from trading_tool.models import Bar, Signal


def _moving_average(values: list[float], window: int) -> float:
    if len(values) < window:
        raise ValueError(f"Need at least {window} values, got {len(values)}")
    return mean(values[-window:])


def _volatility(values: list[float], window: int) -> float:
    if len(values) < window + 1:
        raise ValueError(f"Need at least {window + 1} values, got {len(values)}")
    returns = []
    recent = values[-(window + 1) :]
    for previous, current in zip(recent, recent[1:]):
        returns.append((current - previous) / previous)
    return pstdev(returns)


class TrendFollowingStrategy:
    """Fast/slow moving-average momentum with a minimum volatility threshold."""

    def __init__(
        self,
        fast_window: int,
        slow_window: int,
        vol_window: int,
        min_volatility: float = 0.002,
        min_trend_gap: float = 0.0,
    ) -> None:
        if fast_window >= slow_window:
            raise ValueError("fast_window must be smaller than slow_window")
        self.fast_window = fast_window
        self.slow_window = slow_window
        self.vol_window = vol_window
        self.min_volatility = min_volatility
        self.min_trend_gap = min_trend_gap

    def evaluate(self, symbol: str, bars: list[Bar]) -> Signal:
        closes = [bar.close for bar in bars]
        fast_ma = _moving_average(closes, self.fast_window)
        slow_ma = _moving_average(closes, self.slow_window)
        vol = _volatility(closes, self.vol_window)
        last_price = closes[-1]

        ma_gap = (fast_ma - slow_ma) / slow_ma
        confidence = min(abs(ma_gap) * 100, 1.0)

        if vol < self.min_volatility:
            return Signal(
                symbol=symbol,
                action="hold",
                confidence=0.2,
                reason="Volatility filter blocked entry in a low-movement regime.",
                price=last_price,
                fast_ma=fast_ma,
                slow_ma=slow_ma,
                volatility=vol,
            )

        if ma_gap > self.min_trend_gap:
            return Signal(
                symbol=symbol,
                action="buy",
                confidence=confidence,
                reason="Fast moving average is above slow moving average.",
                price=last_price,
                fast_ma=fast_ma,
                slow_ma=slow_ma,
                volatility=vol,
            )

        if ma_gap < -self.min_trend_gap:
            return Signal(
                symbol=symbol,
                action="sell",
                confidence=confidence,
                reason="Fast moving average is below slow moving average.",
                price=last_price,
                fast_ma=fast_ma,
                slow_ma=slow_ma,
                volatility=vol,
            )

        return Signal(
            symbol=symbol,
            action="hold",
            confidence=0.1,
            reason="Moving averages are effectively flat.",
            price=last_price,
            fast_ma=fast_ma,
            slow_ma=slow_ma,
            volatility=vol,
        )
