"""
Input validation and normalization for order parameters.

All validation happens here, isolated from both the CLI layer (argument
parsing) and the client layer (API calls), so it can be unit-tested in
isolation and reused if a second front-end (e.g. a web UI) is ever added.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from bot.exceptions import ValidationError

VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT", "STOP"}  # STOP = bonus stop-limit
VALID_TIME_IN_FORCE = {"GTC", "IOC", "FOK"}

# Basic sanity check: 2-15 upper-case letters/digits ending in a quote asset.
_SYMBOL_RE = re.compile(r"^[A-Z0-9]{5,15}$")


@dataclass(frozen=True)
class OrderRequest:
    """Validated, normalized representation of an order to be placed."""

    symbol: str
    side: str
    order_type: str
    quantity: float
    price: float | None = None
    stop_price: float | None = None
    time_in_force: str = "GTC"

    def as_summary_dict(self) -> dict:
        d = {
            "symbol": self.symbol,
            "side": self.side,
            "type": self.order_type,
            "quantity": self.quantity,
        }
        if self.price is not None:
            d["price"] = self.price
        if self.stop_price is not None:
            d["stopPrice"] = self.stop_price
        if self.order_type in ("LIMIT", "STOP"):
            d["timeInForce"] = self.time_in_force
        return d


def validate_symbol(symbol: str) -> str:
    symbol = (symbol or "").strip().upper()
    if not symbol:
        raise ValidationError("Symbol must not be empty.")
    if not _SYMBOL_RE.match(symbol):
        raise ValidationError(
            f"'{symbol}' doesn't look like a valid futures symbol "
            "(expected something like 'BTCUSDT')."
        )
    return symbol


def validate_side(side: str) -> str:
    side = (side or "").strip().upper()
    if side not in VALID_SIDES:
        raise ValidationError(f"Side must be one of {sorted(VALID_SIDES)}, got '{side}'.")
    return side


def validate_order_type(order_type: str) -> str:
    order_type = (order_type or "").strip().upper()
    if order_type not in VALID_ORDER_TYPES:
        raise ValidationError(
            f"Order type must be one of {sorted(VALID_ORDER_TYPES)}, got '{order_type}'."
        )
    return order_type


def validate_quantity(quantity) -> float:
    try:
        quantity = float(quantity)
    except (TypeError, ValueError):
        raise ValidationError(f"Quantity must be a number, got '{quantity}'.")
    if quantity <= 0:
        raise ValidationError("Quantity must be greater than 0.")
    return quantity


def validate_price(price, *, required: bool, field_name: str = "price") -> float | None:
    if price is None or price == "":
        if required:
            raise ValidationError(f"{field_name} is required for this order type.")
        return None
    try:
        price = float(price)
    except (TypeError, ValueError):
        raise ValidationError(f"{field_name} must be a number, got '{price}'.")
    if price <= 0:
        raise ValidationError(f"{field_name} must be greater than 0.")
    return price


def validate_time_in_force(tif: str) -> str:
    tif = (tif or "GTC").strip().upper()
    if tif not in VALID_TIME_IN_FORCE:
        raise ValidationError(
            f"time_in_force must be one of {sorted(VALID_TIME_IN_FORCE)}, got '{tif}'."
        )
    return tif


def build_order_request(
    *,
    symbol: str,
    side: str,
    order_type: str,
    quantity,
    price=None,
    stop_price=None,
    time_in_force: str = "GTC",
) -> OrderRequest:
    """Validate all raw inputs and return a normalized OrderRequest, or raise ValidationError."""
    symbol = validate_symbol(symbol)
    side = validate_side(side)
    order_type = validate_order_type(order_type)
    quantity = validate_quantity(quantity)
    tif = validate_time_in_force(time_in_force)

    price_val = validate_price(price, required=(order_type in ("LIMIT", "STOP")))
    stop_price_val = validate_price(
        stop_price, required=(order_type == "STOP"), field_name="stop_price"
    )

    return OrderRequest(
        symbol=symbol,
        side=side,
        order_type=order_type,
        quantity=quantity,
        price=price_val,
        stop_price=stop_price_val,
        time_in_force=tif,
    )
