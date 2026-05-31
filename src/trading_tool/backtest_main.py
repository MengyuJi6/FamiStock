from __future__ import annotations

from trading_tool.backtest import Backtester
from trading_tool.broker.alpaca import AlpacaBroker
from trading_tool.config import get_settings
from trading_tool.data.simulation import generate_sample_bars
from trading_tool.strategy.trend_following import TrendFollowingStrategy


def _load_bars(symbol: str, bar_lookback: int, timeframe: str) -> list:
    settings = get_settings()
    if settings.broker_mode == "alpaca_paper":
        broker = AlpacaBroker(
            api_key=settings.alpaca_api_key,
            api_secret=settings.alpaca_api_secret,
            base_url=settings.alpaca_base_url,
        )
        return broker.get_bars(symbol, bar_lookback, timeframe=timeframe)
    return generate_sample_bars(symbol, bar_lookback)


def main() -> None:
    settings = get_settings()
    strategy = TrendFollowingStrategy(
        fast_window=settings.fast_window,
        slow_window=settings.slow_window,
        vol_window=settings.vol_window,
        min_volatility=settings.min_volatility,
        min_trend_gap=settings.min_trend_gap,
    )
    min_bars = max(settings.slow_window, settings.vol_window + 1)
    backtester = Backtester(
        strategy=strategy,
        starting_cash=10_000.0,
        max_position_notional=settings.max_position_notional,
        min_bars=min_bars,
    )

    for symbol in settings.symbols:
        bars = _load_bars(symbol, settings.bar_lookback, settings.bar_timeframe)
        result = backtester.run(symbol, bars)
        metrics = result.metrics
        print(f"[{symbol}]")
        print(f"Start cash: ${metrics.starting_cash:.2f}")
        print(f"End equity: ${metrics.ending_equity:.2f}")
        print(f"Return: {metrics.total_return_pct:.2f}%")
        print(f"Max drawdown: {metrics.max_drawdown_pct:.2f}%")
        print(f"Trades: {metrics.total_trades}")
        print(f"Win rate: {metrics.win_rate_pct:.2f}%")
        if result.trades:
            last_trade = result.trades[-1]
            print(
                "Last trade: "
                f"{last_trade.side.upper()} {last_trade.quantity} {last_trade.symbol} "
                f"@ ${last_trade.price:.2f}"
            )
        else:
            print("Last trade: none")
        print("-" * 40)


if __name__ == "__main__":
    main()
