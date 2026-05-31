# AI Trading Tool Starter

This project is a safe starting point for building an AI-assisted trading tool with Alpaca paper trading.

The initial version focuses on:

- a simple trend-following strategy
- hard risk checks before any order is allowed
- a broker adapter for Alpaca paper trading
- an AI recommendation layer that can be added without giving the model direct control

## Why this strategy first

We start with moving-average momentum because it is simple, common, and easy to validate. The first version uses:

- fast and slow moving averages
- a volatility filter to avoid noisy entries
- fixed risk limits and position sizing

This is intentionally boring. Boring is good when money is involved.

## Project layout

```text
src/trading_tool/
  broker/
  data/
  strategy/
  agent/
  config.py
  engine.py
  main.py
```

## Quick start

1. Create a virtual environment.
2. Install dependencies with `pip install -e .`
3. Copy `.env.example` to `.env`
4. Run a dry simulation with `python -m trading_tool.main`
5. Run a basic backtest with `python -m trading_tool.backtest_main`
6. Verify Alpaca paper connectivity with `python -m trading_tool.account_check`
7. Run the auto-trader loop with `python -c "import sys; sys.path.insert(0, 'src'); from trading_tool.main import run_forever; run_forever()"`

When your Alpaca paper account is ready, add your keys to `.env` and switch `BROKER_MODE=alpaca_paper`.

## Safety model

The AI layer is advisory only.

- Strategy code produces signals.
- Risk rules decide whether trading is allowed.
- Broker adapter submits orders only after risk checks pass.

That lets us add AI without making it the final authority on order placement.

## Backtesting

The starter backtester uses the same trend-following strategy on generated sample bars, or Alpaca historical bars when `BROKER_MODE=alpaca_paper`.

It reports:

- ending equity
- total return
- max drawdown
- total trades
- win rate

This is intentionally lightweight. It is useful for iteration, not for claiming production-grade performance.

## Market Hours And Time Zones

Your machine can run in Pacific Time while the runner evaluates market hours in Eastern Time.

- default market timezone: `America/New_York`
- default market session: `09:30` to `16:00`

When the market is closed, the paper-trading runner exits without sending orders.

## Logging

Each runner pass writes a record to SQLite in `trading_tool.db` by default. This lets us inspect signals and order outcomes later.

## Safer Intraday Defaults

The current defaults are tuned for a safer first paper-trading setup:

- symbols: `SPY,QQQ`
- timeframe: `5Min`
- no new entries after `15:30 ET`
- forced flattening after `15:55 ET`
- no overnight positions by default
- cooldown after a losing exit
- max 2 open positions
