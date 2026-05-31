from __future__ import annotations

from trading_tool.broker.alpaca import AlpacaBroker
from trading_tool.config import get_settings


def main() -> None:
    settings = get_settings()
    if settings.broker_mode != "alpaca_paper":
        raise SystemExit("Set BROKER_MODE=alpaca_paper in .env before running account check.")
    if not settings.alpaca_api_key or not settings.alpaca_api_secret:
        raise SystemExit("Missing Alpaca API credentials in .env.")

    broker = AlpacaBroker(
        api_key=settings.alpaca_api_key,
        api_secret=settings.alpaca_api_secret,
        base_url=settings.alpaca_base_url,
    )
    try:
        account = broker.get_account()
    except RuntimeError as exc:
        raise SystemExit(
            "Account check failed. Confirm these are paper-trading credentials, "
            "that the key and secret were copied exactly, and that the account is active.\n"
            f"Details: {exc}"
        ) from exc
    print("Paper account connection OK")
    print(f"Equity: ${account.equity:.2f}")
    print(f"Cash: ${account.cash:.2f}")
    print(f"Day PnL: ${account.day_pnl:.2f}")


if __name__ == "__main__":
    main()
