from __future__ import annotations

from decimal import Decimal
from typing import Any

from trading_bot.bot.client import BinanceFuturesClient


class OrderService:
    """Builds Binance order payloads and delegates placement to the client."""

    def __init__(self, client: BinanceFuturesClient) -> None:
        self.client = client

    def place_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: Decimal,
        price: Decimal | None = None,
        stop_price: Decimal | None = None,
    ) -> dict[str, Any]:
        params = {
            "symbol": symbol,
            "side": side,
            "type": self._binance_type(order_type),
            "quantity": self._format_decimal(quantity),
            "newOrderRespType": "RESULT",
        }

        if order_type == "LIMIT":
            params["timeInForce"] = "GTC"
            params["price"] = self._format_decimal(price)
        elif order_type == "STOP_LIMIT":
            params["timeInForce"] = "GTC"
            params["price"] = self._format_decimal(price)
            params["stopPrice"] = self._format_decimal(stop_price)

        return self.client.new_order(params)

    @staticmethod
    def _binance_type(order_type: str) -> str:
        if order_type == "STOP_LIMIT":
            return "STOP"
        return order_type

    @staticmethod
    def _format_decimal(value: Decimal | None) -> str:
        if value is None:
            raise ValueError("Decimal value is required")
        return format(value.normalize(), "f")
