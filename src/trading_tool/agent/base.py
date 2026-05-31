from __future__ import annotations

from abc import ABC, abstractmethod

from trading_tool.models import Signal


class AgentAdvisor(ABC):
    @abstractmethod
    def review_signal(self, signal: Signal) -> str:
        raise NotImplementedError
