from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation


VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT", "STOP_LIMIT"}
SYMBOL_PATTERN = re.compile(r"^[A-Z0-9]{5,20}$")


class ValidationError(Exception):
    """Raised when CLI input is invalid."""


def validate_order_input(
    symbol: str,
    side: str,
    order_type: str,
    quantity: str,
    price: str | None = None,
    stop_price: str | None = None,
) -> dict:
    normalized_symbol = validate_symbol(symbol)
    normalized_side = validate_side(side)
    normalized_type = validate_order_type(order_type)
    parsed_quantity = parse_positive_decimal(quantity, "quantity")

    parsed_price = None
    parsed_stop_price = None

    if normalized_type == "MARKET":
        if price is not None:
            raise ValidationError("price is not allowed for MARKET orders")
        if stop_price is not None:
            raise ValidationError("stop-price is not allowed for MARKET orders")

    if normalized_type == "LIMIT":
        if price is None:
            raise ValidationError("price is required for LIMIT orders")
        parsed_price = parse_positive_decimal(price, "price")
        if stop_price is not None:
            raise ValidationError("stop-price is only supported for STOP_LIMIT orders")

    if normalized_type == "STOP_LIMIT":
        if price is None:
            raise ValidationError("price is required for STOP_LIMIT orders")
        if stop_price is None:
            raise ValidationError("stop-price is required for STOP_LIMIT orders")
        parsed_price = parse_positive_decimal(price, "price")
        parsed_stop_price = parse_positive_decimal(stop_price, "stop-price")

    return {
        "symbol": normalized_symbol,
        "side": normalized_side,
        "order_type": normalized_type,
        "quantity": parsed_quantity,
        "price": parsed_price,
        "stop_price": parsed_stop_price,
    }


def validate_symbol(symbol: str) -> str:
    normalized = symbol.strip().upper()
    if not SYMBOL_PATTERN.match(normalized):
        raise ValidationError("symbol must be 5-20 uppercase letters/numbers, e.g. BTCUSDT")
    if not normalized.endswith("USDT"):
        raise ValidationError("this bot supports USDT-M futures symbols only, e.g. BTCUSDT")
    return normalized


def validate_side(side: str) -> str:
    normalized = side.strip().upper()
    if normalized not in VALID_SIDES:
        raise ValidationError("side must be BUY or SELL")
    return normalized


def validate_order_type(order_type: str) -> str:
    normalized = order_type.strip().upper().replace("-", "_")
    if normalized not in VALID_ORDER_TYPES:
        raise ValidationError("type must be MARKET, LIMIT, or STOP_LIMIT")
    return normalized


def parse_positive_decimal(value: str, field_name: str) -> Decimal:
    try:
        parsed = Decimal(value)
    except (InvalidOperation, TypeError) as exc:
        raise ValidationError(f"{field_name} must be a valid decimal number") from exc

    if parsed <= 0:
        raise ValidationError(f"{field_name} must be greater than zero")
    return parsed
