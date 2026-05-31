from __future__ import annotations

import time
from datetime import timedelta

from trading_tool.agent.noop import NoOpAdvisor
from trading_tool.clock import MarketClock
from trading_tool.broker.alpaca import AlpacaBroker
from trading_tool.broker.base import Broker
from trading_tool.broker.simulation import SimulationBroker
from trading_tool.config import get_settings
from trading_tool.engine import TradingEngine
from trading_tool.risk import RiskManager
from trading_tool.storage import SQLiteRunLogger
from trading_tool.strategy.trend_following import TrendFollowingStrategy


def build_broker() -> Broker:
    settings = get_settings()
    if settings.broker_mode == "alpaca_paper":
        return AlpacaBroker(
            api_key=settings.alpaca_api_key,
            api_secret=settings.alpaca_api_secret,
            base_url=settings.alpaca_base_url,
        )
    return SimulationBroker()


def main() -> None:
    settings = get_settings()
    broker = build_broker()
    clock = MarketClock(
        timezone_name=settings.market_timezone,
        open_time_text=settings.market_open_time,
        close_time_text=settings.market_close_time,
        entry_cutoff_text=settings.no_new_entries_after,
        force_flat_text=settings.force_flat_after,
    )
    strategy = TrendFollowingStrategy(
        fast_window=settings.fast_window,
        slow_window=settings.slow_window,
        vol_window=settings.vol_window,
        min_volatility=settings.min_volatility,
        min_trend_gap=settings.min_trend_gap,
    )
    risk_manager = RiskManager(
        max_position_notional=settings.max_position_notional,
        max_daily_loss=settings.max_daily_loss,
    )
    advisor = NoOpAdvisor()
    run_logger = SQLiteRunLogger(settings.database_path)
    engine = TradingEngine(
        broker=broker,
        strategy=strategy,
        risk_manager=risk_manager,
        advisor=advisor,
        max_position_notional=settings.max_position_notional,
        bar_timeframe=settings.bar_timeframe,
        run_logger=run_logger,
        strategy_name="trend_following_v1",
    )

    market_now = clock.now_market_time()
    if settings.broker_mode == "alpaca_paper" and not clock.is_market_open(market_now):
        print(
            "Market is closed. "
            f"Current market time is {market_now.strftime('%Y-%m-%d %H:%M %Z')}."
        )
        return

    allow_entries = not clock.is_past_entry_cutoff(market_now)
    force_flat = (not settings.allow_overnight) and clock.is_past_force_flat(market_now)

    for symbol in settings.symbols:
        cooldown_active = False
        last_loss_exit = run_logger.get_last_loss_exit(symbol)
        if last_loss_exit is not None:
            cooldown_until = last_loss_exit.astimezone(clock.timezone) + timedelta(
                minutes=settings.cooldown_minutes_after_loss
            )
            cooldown_active = market_now < cooldown_until
        result = engine.run_once(
            symbol=symbol,
            bar_lookback=settings.bar_lookback,
            allow_entries=allow_entries,
            force_flat=force_flat,
            max_open_positions=settings.max_open_positions,
            cooldown_active=cooldown_active,
        )
        print(f"[{result.symbol}]")
        print(f"Action: {result.action}")
        print(f"Signal: {result.signal}")
        print(f"Advisor: {result.ai_note}")
        print(f"Order: {result.order_status}")
        if result.reconciliation:
            print(f"Reconciliation: {result.reconciliation}")
        print("-" * 40)

    open_orders = broker.list_open_orders()
    print(f"Open orders after cycle: {len(open_orders)}")


def run_forever() -> None:
    settings = get_settings()
    while True:
        main()
        print(f"Sleeping for {settings.runner_interval_seconds} seconds.")
        time.sleep(settings.runner_interval_seconds)


if __name__ == "__main__":
    main()
