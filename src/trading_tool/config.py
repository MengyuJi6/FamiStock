from __future__ import annotations

from functools import lru_cache
from os import getenv
from dataclasses import dataclass, field
from pathlib import Path


def _load_dotenv() -> None:
    env_path = Path(".env")
    if not env_path.exists():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        if key and getenv(key) is None:
            # Import locally to keep module-level imports minimal.
            import os

            os.environ[key] = value.strip()


@dataclass(frozen=True)
class Settings:
    app_env: str = "dev"
    broker_mode: str = "simulation"
    symbols: list[str] = field(default_factory=lambda: ["SPY", "QQQ"])
    bar_lookback: int = 200
    bar_timeframe: str = "5Min"
    fast_window: int = 20
    slow_window: int = 50
    vol_window: int = 20
    min_volatility: float = 0.0005
    min_trend_gap: float = 0.0001
    max_position_notional: float = 1000.0
    max_daily_loss: float = 200.0
    risk_per_trade: float = 0.01
    max_open_positions: int = 2
    no_new_entries_after: str = "15:30"
    force_flat_after: str = "15:55"
    cooldown_minutes_after_loss: int = 30
    allow_overnight: bool = False
    runner_interval_seconds: int = 60
    market_timezone: str = "America/New_York"
    market_open_time: str = "09:30"
    market_close_time: str = "16:00"
    database_path: str = "trading_tool.db"
    alpaca_api_key: str = ""
    alpaca_api_secret: str = ""
    alpaca_base_url: str = "https://paper-api.alpaca.markets"
    openai_api_key: str = ""
    openai_model: str = "gpt-5.4-mini"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    _load_dotenv()
    raw_symbols = getenv("SYMBOLS", "SPY,QQQ")
    return Settings(
        app_env=getenv("APP_ENV", "dev"),
        broker_mode=getenv("BROKER_MODE", "simulation"),
        symbols=[item.strip().upper() for item in raw_symbols.split(",") if item.strip()],
        bar_lookback=int(getenv("BAR_LOOKBACK", "200")),
        bar_timeframe=getenv("BAR_TIMEFRAME", "5Min"),
        fast_window=int(getenv("FAST_WINDOW", "20")),
        slow_window=int(getenv("SLOW_WINDOW", "50")),
        vol_window=int(getenv("VOL_WINDOW", "20")),
        min_volatility=float(getenv("MIN_VOLATILITY", "0.0005")),
        min_trend_gap=float(getenv("MIN_TREND_GAP", "0.0001")),
        max_position_notional=float(getenv("MAX_POSITION_NOTIONAL", "1000")),
        max_daily_loss=float(getenv("MAX_DAILY_LOSS", "200")),
        risk_per_trade=float(getenv("RISK_PER_TRADE", "0.01")),
        max_open_positions=int(getenv("MAX_OPEN_POSITIONS", "2")),
        no_new_entries_after=getenv("NO_NEW_ENTRIES_AFTER", "15:30"),
        force_flat_after=getenv("FORCE_FLAT_AFTER", "15:55"),
        cooldown_minutes_after_loss=int(getenv("COOLDOWN_MINUTES_AFTER_LOSS", "30")),
        allow_overnight=getenv("ALLOW_OVERNIGHT", "false").lower() in {"1", "true", "yes", "on"},
        runner_interval_seconds=int(getenv("RUNNER_INTERVAL_SECONDS", "60")),
        market_timezone=getenv("MARKET_TIMEZONE", "America/New_York"),
        market_open_time=getenv("MARKET_OPEN_TIME", "09:30"),
        market_close_time=getenv("MARKET_CLOSE_TIME", "16:00"),
        database_path=getenv("DATABASE_PATH", "trading_tool.db"),
        alpaca_api_key=getenv("ALPACA_API_KEY", ""),
        alpaca_api_secret=getenv("ALPACA_API_SECRET", ""),
        alpaca_base_url=getenv("ALPACA_BASE_URL", "https://paper-api.alpaca.markets"),
        openai_api_key=getenv("OPENAI_API_KEY", ""),
        openai_model=getenv("OPENAI_MODEL", "gpt-5.4-mini"),
    )
