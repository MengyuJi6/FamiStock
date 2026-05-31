from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Literal


Side = Literal["buy", "sell"]
SignalAction = Literal["buy", "sell", "hold"]
OrderStatus = Literal[
    "new",
    "accepted",
    "pending_new",
    "partially_filled",
    "filled",
    "done_for_day",
    "canceled",
    "expired",
    "replaced",
    "pending_cancel",
    "pending_replace",
    "rejected",
    "stopped",
    "suspended",
    "calculated",
    "held",
    "unknown",
]


@dataclass(frozen=True)
class Bar:
    timestamp: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float


@dataclass(frozen=True)
class Signal:
    symbol: str
    action: SignalAction
    confidence: float
    reason: str
    price: float
    fast_ma: float
    slow_ma: float
    volatility: float


@dataclass(frozen=True)
class OrderRequest:
    symbol: str
    side: Side
    quantity: int
    notional: float
    reason: str
    client_order_id: str = ""


@dataclass(frozen=True)
class Position:
    symbol: str
    quantity: int
    avg_entry_price: float


@dataclass(frozen=True)
class BrokerOrder:
    id: str
    client_order_id: str
    symbol: str
    side: Side
    quantity: int
    status: OrderStatus
    filled_quantity: int
    filled_avg_price: float | None
    created_at: datetime


@dataclass(frozen=True)
class AccountSnapshot:
    equity: float
    cash: float
    day_pnl: float


@dataclass(frozen=True)
class BacktestTrade:
    symbol: str
    side: Side
    quantity: int
    price: float
    timestamp: datetime
    reason: str


@dataclass(frozen=True)
class EquityPoint:
    timestamp: datetime
    equity: float


@dataclass(frozen=True)
class RunLogRecord:
    symbol: str
    action: str
    signal_reason: str
    ai_note: str
    order_status: str
    price: float
    timestamp: datetime
    client_order_id: str = ""
    was_loss_exit: bool = False
    reconciled_status: str = ""
    reconciled_filled_qty: int = 0
