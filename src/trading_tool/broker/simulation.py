from __future__ import annotations

from datetime import datetime, timezone

from trading_tool.broker.base import Broker
from trading_tool.data.simulation import generate_sample_bars
from trading_tool.models import AccountSnapshot, Bar, BrokerOrder, OrderRequest, Position


class SimulationBroker(Broker):
    def __init__(self) -> None:
        self.orders: dict[str, BrokerOrder] = {}

    def get_account(self) -> AccountSnapshot:
        return AccountSnapshot(equity=25_000.0, cash=10_000.0, day_pnl=0.0)

    def get_positions(self) -> list[Position]:
        return []

    def get_bars(self, symbol: str, limit: int, timeframe: str = "1Min") -> list[Bar]:
        return generate_sample_bars(symbol, limit)

    def submit_order(self, order: OrderRequest) -> str:
        broker_order = BrokerOrder(
            id=order.client_order_id or f"sim-{len(self.orders) + 1}",
            client_order_id=order.client_order_id,
            symbol=order.symbol,
            side=order.side,
            quantity=order.quantity,
            status="filled",
            filled_quantity=order.quantity,
            filled_avg_price=(order.notional / order.quantity) if order.quantity else None,
            created_at=datetime.now(timezone.utc),
        )
        if order.client_order_id:
            self.orders[order.client_order_id] = broker_order
        return (
            f"SIMULATED ORDER: {order.side.upper()} {order.quantity} {order.symbol} "
            f"(${order.notional:.2f}) client_order_id={order.client_order_id}"
        )

    def get_order_by_client_order_id(self, client_order_id: str) -> BrokerOrder | None:
        return self.orders.get(client_order_id)

    def list_open_orders(self) -> list[BrokerOrder]:
        return [order for order in self.orders.values() if order.status not in {"filled", "canceled", "rejected", "expired"}]
