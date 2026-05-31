from __future__ import annotations

from abc import ABC, abstractmethod

from trading_tool.models import AccountSnapshot, Bar, BrokerOrder, OrderRequest, Position


class Broker(ABC):
    @abstractmethod
    def get_account(self) -> AccountSnapshot:
        raise NotImplementedError

    @abstractmethod
    def get_positions(self) -> list[Position]:
        raise NotImplementedError

    @abstractmethod
    def get_bars(self, symbol: str, limit: int, timeframe: str = "1Min") -> list[Bar]:
        raise NotImplementedError

    @abstractmethod
    def submit_order(self, order: OrderRequest) -> str:
        raise NotImplementedError

    @abstractmethod
    def get_order_by_client_order_id(self, client_order_id: str) -> BrokerOrder | None:
        raise NotImplementedError

    @abstractmethod
    def list_open_orders(self) -> list[BrokerOrder]:
        raise NotImplementedError
