from __future__ import annotations

import argparse
import sys
from decimal import Decimal

from trading_bot.bot.client import BinanceAPIError, BinanceFuturesClient, NetworkError
from trading_bot.bot.logging_config import get_logger, setup_logging
from trading_bot.bot.orders import OrderService
from trading_bot.bot.settings import get_credentials
from trading_bot.bot.validators import ValidationError, validate_order_input


DEFAULT_BASE_URL = "https://testnet.binancefuture.com"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Place orders on Binance USDT-M Futures Testnet."
    )
    parser.add_argument("--symbol", required=True, help="Trading symbol, e.g. BTCUSDT")
    parser.add_argument("--side", required=True, help="BUY or SELL")
    parser.add_argument("--type", required=True, help="MARKET, LIMIT, or STOP_LIMIT")
    parser.add_argument("--quantity", required=True, help="Order quantity, e.g. 0.001")
    parser.add_argument("--price", help="Limit price. Required for LIMIT and STOP_LIMIT.")
    parser.add_argument("--stop-price", help="Stop trigger price. Required for STOP_LIMIT.")
    parser.add_argument(
        "--base-url",
        default=DEFAULT_BASE_URL,
        help=f"Binance Futures base URL. Default: {DEFAULT_BASE_URL}",
    )
    parser.add_argument(
        "--recv-window",
        type=int,
        default=5000,
        help="Binance recvWindow in milliseconds. Default: 5000",
    )
    parser.add_argument(
        "--log-file",
        default="logs/trading_bot.log",
        help="Path to the API log file. Default: logs/trading_bot.log",
    )
    return parser


def print_request_summary(order_request: dict[str, str | Decimal]) -> None:
    print("Order Request Summary")
    print(f"Symbol: {order_request['symbol']}")
    print(f"Side: {order_request['side']}")
    print(f"Type: {order_request['order_type']}")
    print(f"Quantity: {order_request['quantity']}")
    if order_request.get("price") is not None:
        print(f"Price: {order_request['price']}")
    if order_request.get("stop_price") is not None:
        print(f"Stop Price: {order_request['stop_price']}")
    print()


def print_response_details(response: dict) -> None:
    print("Order Response Details")
    print(f"Order ID: {response.get('orderId', 'N/A')}")
    print(f"Status: {response.get('status', 'N/A')}")
    print(f"Executed Qty: {response.get('executedQty', 'N/A')}")
    print(f"Average Price: {response.get('avgPrice', 'N/A')}")


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    setup_logging(args.log_file)
    logger = get_logger(__name__)

    try:
        order_request = validate_order_input(
            symbol=args.symbol,
            side=args.side,
            order_type=args.type,
            quantity=args.quantity,
            price=args.price,
            stop_price=args.stop_price,
        )
        api_key, api_secret = get_credentials()
        print_request_summary(order_request)

        client = BinanceFuturesClient(
            api_key=api_key,
            api_secret=api_secret,
            base_url=args.base_url,
            recv_window=args.recv_window,
        )
        service = OrderService(client)
        response = service.place_order(**order_request)

        print("Order placed successfully.")
        print_response_details(response)
        return 0
    except ValidationError as exc:
        logger.warning("Validation failed: %s", exc)
        print(f"Validation error: {exc}", file=sys.stderr)
        return 2
    except BinanceAPIError as exc:
        logger.exception("Binance API error: %s", exc)
        print(f"Order failed: {exc}", file=sys.stderr)
        return 1
    except NetworkError as exc:
        logger.exception("Network error: %s", exc)
        print(f"Network error: {exc}", file=sys.stderr)
        return 1
    except Exception as exc:
        logger.exception("Unexpected error: %s", exc)
        print(f"Unexpected error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
