from __future__ import annotations

from dataclasses import dataclass

from trading_tool.models import BacktestTrade, Bar, EquityPoint, Position
from trading_tool.strategy.trend_following import TrendFollowingStrategy


@dataclass(frozen=True)
class BacktestMetrics:
    starting_cash: float
    ending_equity: float
    total_return_pct: float
    max_drawdown_pct: float
    total_trades: int
    win_rate_pct: float


@dataclass(frozen=True)
class BacktestResult:
    symbol: str
    metrics: BacktestMetrics
    trades: list[BacktestTrade]
    equity_curve: list[EquityPoint]


class Backtester:
    def __init__(
        self,
        strategy: TrendFollowingStrategy,
        starting_cash: float,
        max_position_notional: float,
        min_bars: int,
    ) -> None:
        self.strategy = strategy
        self.starting_cash = starting_cash
        self.max_position_notional = max_position_notional
        self.min_bars = min_bars

    def run(self, symbol: str, bars: list[Bar]) -> BacktestResult:
        cash = self.starting_cash
        position: Position | None = None
        trades: list[BacktestTrade] = []
        equity_curve: list[EquityPoint] = []
        realized_pnls: list[float] = []

        for index in range(self.min_bars, len(bars) + 1):
            window = bars[:index]
            current_bar = window[-1]
            signal = self.strategy.evaluate(symbol, window)

            if signal.action == "buy" and position is None:
                quantity = int(min(cash, self.max_position_notional) // current_bar.close)
                if quantity > 0:
                    cost = quantity * current_bar.close
                    cash -= cost
                    position = Position(
                        symbol=symbol,
                        quantity=quantity,
                        avg_entry_price=current_bar.close,
                    )
                    trades.append(
                        BacktestTrade(
                            symbol=symbol,
                            side="buy",
                            quantity=quantity,
                            price=current_bar.close,
                            timestamp=current_bar.timestamp,
                            reason=signal.reason,
                        )
                    )

            elif signal.action == "sell" and position is not None:
                proceeds = position.quantity * current_bar.close
                cash += proceeds
                realized_pnls.append(
                    (current_bar.close - position.avg_entry_price) * position.quantity
                )
                trades.append(
                    BacktestTrade(
                        symbol=symbol,
                        side="sell",
                        quantity=position.quantity,
                        price=current_bar.close,
                        timestamp=current_bar.timestamp,
                        reason=signal.reason,
                    )
                )
                position = None

            position_value = 0.0
            if position is not None:
                position_value = position.quantity * current_bar.close
            equity_curve.append(
                EquityPoint(timestamp=current_bar.timestamp, equity=cash + position_value)
            )

        if position is not None:
            final_bar = bars[-1]
            proceeds = position.quantity * final_bar.close
            cash += proceeds
            realized_pnls.append((final_bar.close - position.avg_entry_price) * position.quantity)
            trades.append(
                BacktestTrade(
                    symbol=symbol,
                    side="sell",
                    quantity=position.quantity,
                    price=final_bar.close,
                    timestamp=final_bar.timestamp,
                    reason="Forced exit at end of backtest.",
                )
            )
            equity_curve[-1] = EquityPoint(timestamp=final_bar.timestamp, equity=cash)

        ending_equity = cash
        total_return_pct = ((ending_equity / self.starting_cash) - 1.0) * 100
        max_drawdown_pct = self._max_drawdown_pct(equity_curve)
        closed_trades = [pnl for pnl in realized_pnls if pnl != 0]
        wins = [pnl for pnl in realized_pnls if pnl > 0]
        win_rate_pct = (len(wins) / len(closed_trades) * 100) if closed_trades else 0.0
        metrics = BacktestMetrics(
            starting_cash=self.starting_cash,
            ending_equity=ending_equity,
            total_return_pct=total_return_pct,
            max_drawdown_pct=max_drawdown_pct,
            total_trades=len(trades),
            win_rate_pct=win_rate_pct,
        )
        return BacktestResult(
            symbol=symbol,
            metrics=metrics,
            trades=trades,
            equity_curve=equity_curve,
        )

    @staticmethod
    def _max_drawdown_pct(equity_curve: list[EquityPoint]) -> float:
        peak = 0.0
        max_drawdown = 0.0
        for point in equity_curve:
            if point.equity > peak:
                peak = point.equity
            if peak > 0:
                drawdown = ((peak - point.equity) / peak) * 100
                if drawdown > max_drawdown:
                    max_drawdown = drawdown
        return max_drawdown
