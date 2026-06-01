from __future__ import annotations

import unittest
from decimal import Decimal

from trading_bot.bot.orders import OrderService


class FakeClient:
    def __init__(self) -> None:
        self.params = None

    def new_order(self, params: dict[str, str]) -> dict:
        self.params = params
        return {
            "orderId": 123,
            "status": "NEW",
            "executedQty": "0",
            "avgPrice": "0",
        }


class OrderServiceTests(unittest.TestCase):
    def test_builds_market_order_payload(self) -> None:
        client = FakeClient()
        service = OrderService(client)  # type: ignore[arg-type]

        response = service.place_order(
            symbol="BTCUSDT",
            side="BUY",
            order_type="MARKET",
            quantity=Decimal("0.001"),
        )

        self.assertEqual(response["orderId"], 123)
        self.assertEqual(
            client.params,
            {
                "symbol": "BTCUSDT",
                "side": "BUY",
                "type": "MARKET",
                "quantity": "0.001",
                "newOrderRespType": "RESULT",
            },
        )

    def test_builds_limit_order_payload(self) -> None:
        client = FakeClient()
        service = OrderService(client)  # type: ignore[arg-type]

        service.place_order(
            symbol="BTCUSDT",
            side="SELL",
            order_type="LIMIT",
            quantity=Decimal("0.001"),
            price=Decimal("120000"),
        )

        self.assertEqual(client.params["type"], "LIMIT")
        self.assertEqual(client.params["timeInForce"], "GTC")
        self.assertEqual(client.params["price"], "120000")

    def test_builds_stop_limit_order_payload(self) -> None:
        client = FakeClient()
        service = OrderService(client)  # type: ignore[arg-type]

        service.place_order(
            symbol="BTCUSDT",
            side="BUY",
            order_type="STOP_LIMIT",
            quantity=Decimal("0.001"),
            price=Decimal("119500"),
            stop_price=Decimal("119000"),
        )

        self.assertEqual(client.params["type"], "STOP")
        self.assertEqual(client.params["stopPrice"], "119000")


if __name__ == "__main__":
    unittest.main()
