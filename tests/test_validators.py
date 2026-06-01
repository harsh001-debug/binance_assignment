from __future__ import annotations

import unittest
from decimal import Decimal

from trading_bot.bot.validators import ValidationError, validate_order_input


class ValidateOrderInputTests(unittest.TestCase):
    def test_market_order_is_normalized(self) -> None:
        order = validate_order_input(
            symbol="btcusdt",
            side="buy",
            order_type="market",
            quantity="0.001",
        )

        self.assertEqual(order["symbol"], "BTCUSDT")
        self.assertEqual(order["side"], "BUY")
        self.assertEqual(order["order_type"], "MARKET")
        self.assertEqual(order["quantity"], Decimal("0.001"))

    def test_limit_order_requires_price(self) -> None:
        with self.assertRaisesRegex(ValidationError, "price is required"):
            validate_order_input(
                symbol="BTCUSDT",
                side="SELL",
                order_type="LIMIT",
                quantity="0.001",
            )

    def test_stop_limit_requires_stop_price(self) -> None:
        with self.assertRaisesRegex(ValidationError, "stop-price is required"):
            validate_order_input(
                symbol="BTCUSDT",
                side="BUY",
                order_type="STOP_LIMIT",
                quantity="0.001",
                price="119500",
            )

    def test_rejects_non_usdt_symbol(self) -> None:
        with self.assertRaisesRegex(ValidationError, "USDT-M"):
            validate_order_input(
                symbol="ETHBTC",
                side="BUY",
                order_type="MARKET",
                quantity="1",
            )


if __name__ == "__main__":
    unittest.main()
