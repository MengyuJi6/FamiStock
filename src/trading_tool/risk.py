from __future__ import annotations

from trading_tool.models import AccountSnapshot, OrderRequest


class RiskManager:
    def __init__(self, max_position_notional: float, max_daily_loss: float) -> None:
        self.max_position_notional = max_position_notional
        self.max_daily_loss = max_daily_loss

    def allow_order(self, account: AccountSnapshot, order: OrderRequest) -> tuple[bool, str]:
        if account.day_pnl <= -self.max_daily_loss:
            return False, "Daily loss limit reached."
        if order.side == "buy" and order.notional > self.max_position_notional:
            return False, "Order exceeds max position notional."
        if order.side == "buy" and order.notional > account.cash:
            return False, "Insufficient cash for order."
        if order.quantity <= 0:
            return False, "Quantity must be positive."
        return True, "Risk checks passed."
