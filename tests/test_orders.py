from unittest.mock import MagicMock

from bot.exceptions import APIError
from bot.orders import OrderManager
from bot.validators import build_order_request


def test_place_market_order_success():
    mock_client = MagicMock()
    mock_client.create_order.return_value = {
        "orderId": 12345,
        "status": "FILLED",
        "executedQty": "0.01",
        "avgPrice": "65000.00",
    }
    manager = OrderManager(mock_client)
    request = build_order_request(symbol="BTCUSDT", side="BUY", order_type="MARKET", quantity="0.01")

    result = manager.place_order(request)

    assert result["success"] is True
    assert result["response"]["orderId"] == 12345
    mock_client.create_order.assert_called_once_with(
        symbol="BTCUSDT", side="BUY", type="MARKET", quantity=0.01
    )


def test_place_limit_order_builds_correct_params():
    mock_client = MagicMock()
    mock_client.create_order.return_value = {"orderId": 1, "status": "NEW", "executedQty": "0"}
    manager = OrderManager(mock_client)
    request = build_order_request(
        symbol="ETHUSDT", side="SELL", order_type="LIMIT", quantity="1", price="3500"
    )

    manager.place_order(request)

    mock_client.create_order.assert_called_once_with(
        symbol="ETHUSDT", side="SELL", type="LIMIT", quantity=1.0, price=3500.0, timeInForce="GTC"
    )


def test_place_order_handles_api_error_gracefully():
    mock_client = MagicMock()
    mock_client.create_order.side_effect = APIError("Insufficient margin", code=-2019)
    manager = OrderManager(mock_client)
    request = build_order_request(symbol="BTCUSDT", side="BUY", order_type="MARKET", quantity="100")

    result = manager.place_order(request)

    assert result["success"] is False
    assert "Insufficient margin" in result["error"]


def test_dry_run_never_calls_client():
    mock_client = MagicMock()
    manager = OrderManager(mock_client)
    request = build_order_request(symbol="BTCUSDT", side="BUY", order_type="MARKET", quantity="0.01")

    result = manager.place_order(request, dry_run=True)

    assert result["success"] is True
    assert result["dry_run"] is True
    mock_client.create_order.assert_not_called()
