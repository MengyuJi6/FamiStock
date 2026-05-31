from __future__ import annotations

from trading_tool.agent.base import AgentAdvisor
from trading_tool.models import Signal


class NoOpAdvisor(AgentAdvisor):
    def review_signal(self, signal: Signal) -> str:
        return (
            f"AI advisor disabled. Signal={signal.action} for {signal.symbol} "
            f"with confidence={signal.confidence:.2f}."
        )
