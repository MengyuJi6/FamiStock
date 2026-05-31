from __future__ import annotations

from datetime import datetime, timedelta, timezone
import json
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from trading_tool.broker.base import Broker
from trading_tool.models import AccountSnapshot, Bar, BrokerOrder, OrderRequest, Position


class AlpacaBroker(Broker):
    def __init__(self, api_key: str, api_secret: str, base_url: str) -> None:
        self.base_url = base_url.rstrip("/")
        self.headers = {
            "APCA-API-KEY-ID": api_key,
            "APCA-API-SECRET-KEY": api_secret,
            "accept": "application/json",
        }

    def _request(self, method: str, url: str, payload: dict | None = None) -> dict | list:
        body = None
        headers = dict(self.headers)
        if payload is not None:
            body = json.dumps(payload).encode("utf-8")
            headers["content-type"] = "application/json"
        request = Request(url=url, data=body, headers=headers, method=method)
        try:
            with urlopen(request, timeout=15) as response:
                return json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:
            details = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(
                f"Alpaca API request failed with HTTP {exc.code}: {details}"
            ) from exc

    def get_account(self) -> AccountSnapshot:
        payload = self._request("GET", f"{self.base_url}/v2/account")
        equity = float(payload["equity"])
        cash = float(payload["cash"])
        day_pnl = equity - float(payload["last_equity"])
        return AccountSnapshot(equity=equity, cash=cash, day_pnl=day_pnl)

    @staticmethod
    def _parse_order(payload: dict) -> BrokerOrder:
        filled_avg_price = payload.get("filled_avg_price")
        return BrokerOrder(
            id=payload["id"],
            client_order_id=payload.get("client_order_id", ""),
            symbol=payload["symbol"],
            side=payload["side"],
            quantity=int(float(payload["qty"])),
            status=payload.get("status", "unknown"),
            filled_quantity=int(float(payload.get("filled_qty", 0))),
            filled_avg_price=float(filled_avg_price) if filled_avg_price not in {None, ""} else None,
            created_at=datetime.fromisoformat(payload["created_at"].replace("Z", "+00:00")),
        )

    def get_positions(self) -> list[Position]:
        response = self._request("GET", f"{self.base_url}/v2/positions")
        positions = []
        for item in response:
            positions.append(
                Position(
                    symbol=item["symbol"],
                    quantity=int(float(item["qty"])),
                    avg_entry_price=float(item["avg_entry_price"]),
                )
            )
        return positions

    def get_bars(self, symbol: str, limit: int, timeframe: str = "1Min") -> list[Bar]:
        end_time = datetime.now(timezone.utc) - timedelta(minutes=20)
        start_time = end_time - timedelta(days=30)
        params = {
            "timeframe": timeframe,
            "limit": limit,
            "start": start_time.isoformat().replace("+00:00", "Z"),
            "end": end_time.isoformat().replace("+00:00", "Z"),
            "feed": "iex",
        }
        query = urlencode(params)
        payload = self._request("GET", f"https://data.alpaca.markets/v2/stocks/{symbol}/bars?{query}")
        rows = payload.get("bars", [])
        bars = []
        for item in rows:
            bars.append(
                Bar(
                    timestamp=datetime.fromisoformat(item["t"].replace("Z", "+00:00")),
                    open=float(item["o"]),
                    high=float(item["h"]),
                    low=float(item["l"]),
                    close=float(item["c"]),
                    volume=float(item["v"]),
                )
            )
        return bars

    def submit_order(self, order: OrderRequest) -> str:
        payload = {
            "symbol": order.symbol,
            "qty": str(order.quantity),
            "side": order.side,
            "type": "market",
            "time_in_force": "day",
        }
        if order.client_order_id:
            payload["client_order_id"] = order.client_order_id
        data = self._request("POST", f"{self.base_url}/v2/orders", payload=payload)
        return (
            f"ALPACA ORDER: {data['side'].upper()} {data['qty']} {data['symbol']} "
            f"status={data['status']} client_order_id={data.get('client_order_id', '')}"
        )

    def get_order_by_client_order_id(self, client_order_id: str) -> BrokerOrder | None:
        payload = self._request(
            "GET",
            f"{self.base_url}/v2/orders:by_client_order_id?client_order_id={client_order_id}",
        )
        if not isinstance(payload, dict):
            return None
        return self._parse_order(payload)

    def list_open_orders(self) -> list[BrokerOrder]:
        payload = self._request("GET", f"{self.base_url}/v2/orders?status=open&limit=50&direction=desc")
        orders: list[BrokerOrder] = []
        for item in payload:
            orders.append(self._parse_order(item))
        return orders
