import pytest

from bot.exceptions import ValidationError
from bot.validators import build_order_request


def test_market_order_valid():
    req = build_order_request(symbol="btcusdt", side="buy", order_type="market", quantity="0.01")
    assert req.symbol == "BTCUSDT"
    assert req.side == "BUY"
    assert req.order_type == "MARKET"
    assert req.quantity == 0.01
    assert req.price is None


def test_limit_order_requires_price():
    with pytest.raises(ValidationError, match="price is required"):
        build_order_request(symbol="BTCUSDT", side="BUY", order_type="LIMIT", quantity="0.01")


def test_limit_order_valid():
    req = build_order_request(
        symbol="BTCUSDT", side="SELL", order_type="LIMIT", quantity="0.01", price="65000"
    )
    assert req.price == 65000.0
    assert req.time_in_force == "GTC"


def test_stop_order_requires_stop_price():
    with pytest.raises(ValidationError, match="stop_price is required"):
        build_order_request(
            symbol="BTCUSDT", side="SELL", order_type="STOP", quantity="0.01", price="59000"
        )


def test_invalid_side_rejected():
    with pytest.raises(ValidationError, match="Side must be one of"):
        build_order_request(symbol="BTCUSDT", side="HOLD", order_type="MARKET", quantity="1")


def test_invalid_symbol_rejected():
    with pytest.raises(ValidationError, match="doesn't look like"):
        build_order_request(symbol="$$", side="BUY", order_type="MARKET", quantity="1")


def test_negative_quantity_rejected():
    with pytest.raises(ValidationError, match="greater than 0"):
        build_order_request(symbol="BTCUSDT", side="BUY", order_type="MARKET", quantity="-5")


def test_non_numeric_quantity_rejected():
    with pytest.raises(ValidationError, match="must be a number"):
        build_order_request(symbol="BTCUSDT", side="BUY", order_type="MARKET", quantity="abc")


def test_invalid_order_type_rejected():
    with pytest.raises(ValidationError, match="Order type must be one of"):
        build_order_request(symbol="BTCUSDT", side="BUY", order_type="ICEBERG", quantity="1")
