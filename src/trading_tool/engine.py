from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone

from trading_tool.agent.base import AgentAdvisor
from trading_tool.broker.base import Broker
from trading_tool.models import BrokerOrder, OrderRequest, RunLogRecord
from trading_tool.risk import RiskManager
from trading_tool.storage import SQLiteRunLogger
from trading_tool.strategy.trend_following import TrendFollowingStrategy


@dataclass
class EngineResult:
    symbol: str
    action: str
    signal: str
    ai_note: str
    order_status: str
    reconciliation: str = ""


class TradingEngine:
    def __init__(
        self,
        broker: Broker,
        strategy: TrendFollowingStrategy,
        risk_manager: RiskManager,
        advisor: AgentAdvisor,
        max_position_notional: float,
        bar_timeframe: str = "1Min",
        run_logger: SQLiteRunLogger | None = None,
        strategy_name: str = "trend_following_v1",
    ) -> None:
        self.broker = broker
        self.strategy = strategy
        self.risk_manager = risk_manager
        self.advisor = advisor
        self.max_position_notional = max_position_notional
        self.bar_timeframe = bar_timeframe
        self.run_logger = run_logger
        self.strategy_name = strategy_name

    def run_once(
        self,
        symbol: str,
        bar_lookback: int,
        allow_entries: bool = True,
        force_flat: bool = False,
        max_open_positions: int | None = None,
        cooldown_active: bool = False,
    ) -> EngineResult:
        account = self.broker.get_account()
        positions = {item.symbol: item for item in self.broker.get_positions() if item.quantity > 0}
        bars = self.broker.get_bars(symbol, bar_lookback, timeframe=self.bar_timeframe)
        signal = self.strategy.evaluate(symbol, bars)
        ai_note = self.advisor.review_signal(signal)
        existing = positions.get(symbol)

        if force_flat and existing is not None:
            signal_action = "sell"
            signal_reason = "Forced flat before market close."
            order_status = self._submit_order(
                symbol=symbol,
                side="sell",
                quantity=existing.quantity,
                price=signal.price,
                signal_reason=signal_reason,
                ai_note=ai_note,
                loss_exit=signal.price < existing.avg_entry_price,
                account=account,
            )
            return EngineResult(symbol=symbol, action=signal_action, signal=signal_reason, ai_note=ai_note, order_status=order_status, reconciliation=self._reconcile_text(order_status))

        if signal.action == "hold":
            result = EngineResult(
                symbol=symbol,
                action=signal.action,
                signal=signal.reason,
                ai_note=ai_note,
                order_status="No order submitted.",
            )
            self._log(symbol, signal.action, signal.reason, ai_note, result.order_status, signal.price)
            return result

        if signal.action == "sell":
            if existing is None or existing.quantity <= 0:
                result = EngineResult(
                    symbol=symbol,
                    action=signal.action,
                    signal=signal.reason,
                    ai_note=ai_note,
                    order_status="No order submitted. Sell signal ignored because there is no long position.",
                )
                self._log(symbol, signal.action, signal.reason, ai_note, result.order_status, signal.price)
                return result
            order_status = self._submit_order(
                symbol=symbol,
                side="sell",
                quantity=existing.quantity,
                price=signal.price,
                signal_reason=signal.reason,
                ai_note=ai_note,
                loss_exit=signal.price < existing.avg_entry_price,
                account=account,
            )
            return EngineResult(symbol=symbol, action=signal.action, signal=signal.reason, ai_note=ai_note, order_status=order_status, reconciliation=self._reconcile_text(order_status))

        if existing is not None:
            result = EngineResult(
                symbol=symbol,
                action=signal.action,
                signal=signal.reason,
                ai_note=ai_note,
                order_status="No order submitted. Position already open for this symbol.",
            )
            self._log(symbol, signal.action, signal.reason, ai_note, result.order_status, signal.price)
            return result
        if not allow_entries:
            result = EngineResult(
                symbol=symbol,
                action=signal.action,
                signal=signal.reason,
                ai_note=ai_note,
                order_status="No order submitted. Entry window is closed.",
            )
            self._log(symbol, signal.action, signal.reason, ai_note, result.order_status, signal.price)
            return result
        if cooldown_active:
            result = EngineResult(
                symbol=symbol,
                action=signal.action,
                signal=signal.reason,
                ai_note=ai_note,
                order_status="No order submitted. Cooldown is active after a losing exit.",
            )
            self._log(symbol, signal.action, signal.reason, ai_note, result.order_status, signal.price)
            return result
        if max_open_positions is not None and len(positions) >= max_open_positions:
            result = EngineResult(
                symbol=symbol,
                action=signal.action,
                signal=signal.reason,
                ai_note=ai_note,
                order_status="No order submitted. Max open positions reached.",
            )
            self._log(symbol, signal.action, signal.reason, ai_note, result.order_status, signal.price)
            return result

        quantity = max(int(self.max_position_notional // signal.price), 0)
        order_status = self._submit_order(
            symbol=symbol,
            side="buy",
            quantity=quantity,
            price=signal.price,
            signal_reason=signal.reason,
            ai_note=ai_note,
            loss_exit=False,
            account=account,
        )
        return EngineResult(symbol=symbol, action=signal.action, signal=signal.reason, ai_note=ai_note, order_status=order_status, reconciliation=self._reconcile_text(order_status))

    def _submit_order(
        self,
        symbol: str,
        side: str,
        quantity: int,
        price: float,
        signal_reason: str,
        ai_note: str,
        loss_exit: bool,
        account,
    ) -> str:
        client_order_id = self._build_client_order_id(symbol, side)
        order = OrderRequest(
            symbol=symbol,
            side=side,
            quantity=quantity,
            notional=quantity * price,
            reason=signal_reason,
            client_order_id=client_order_id,
        )
        allowed, reason = self.risk_manager.allow_order(account, order)
        if not allowed:
            order_status = f"Blocked by risk manager: {reason}"
            self._log(symbol, side, signal_reason, ai_note, order_status, price, client_order_id, loss_exit=False)
            return order_status
        status = self.broker.submit_order(order)
        reconciled = self._reconcile_order(client_order_id)
        self._log(
            symbol,
            side,
            signal_reason,
            ai_note,
            status,
            price,
            client_order_id,
            loss_exit=loss_exit,
            reconciled_order=reconciled,
        )
        if reconciled is None:
            return f"{status} | reconciliation=not_found"
        return (
            f"{status} | reconciliation=status:{reconciled.status}"
            f", filled_qty:{reconciled.filled_quantity}"
        )

    def _build_client_order_id(self, symbol: str, side: str) -> str:
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
        return f"{self.strategy_name}-{symbol.lower()}-{side}-{timestamp}"[:48]

    def _reconcile_order(self, client_order_id: str) -> BrokerOrder | None:
        if not client_order_id:
            return None
        try:
            return self.broker.get_order_by_client_order_id(client_order_id)
        except RuntimeError:
            return None

    @staticmethod
    def _reconcile_text(order_status: str) -> str:
        marker = " | reconciliation="
        if marker not in order_status:
            return ""
        return order_status.split(marker, 1)[1]

    def _log(
        self,
        symbol: str,
        action: str,
        signal_reason: str,
        ai_note: str,
        order_status: str,
        price: float,
        client_order_id: str = "",
        loss_exit: bool = False,
        reconciled_order: BrokerOrder | None = None,
    ) -> None:
        if self.run_logger is None:
            return
        self.run_logger.log_run(
            RunLogRecord(
                symbol=symbol,
                action=action,
                signal_reason=signal_reason,
                ai_note=ai_note,
                order_status=order_status,
                price=price,
                timestamp=datetime.now(timezone.utc),
                client_order_id=client_order_id,
                was_loss_exit=loss_exit,
                reconciled_status=reconciled_order.status if reconciled_order is not None else "",
                reconciled_filled_qty=reconciled_order.filled_quantity if reconciled_order is not None else 0,
            )
        )
