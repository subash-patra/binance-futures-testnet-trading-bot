"""
Order orchestration layer: takes a validated OrderRequest, logs the
outgoing request, calls the client, logs the response (or error), and
returns a normalized result dict for the CLI to display.
"""

from __future__ import annotations

import logging
from typing import Any

from bot.client import BinanceFuturesClient
from bot.exceptions import APIError, NetworkError, TradingBotError
from bot.validators import OrderRequest

logger = logging.getLogger("trading_bot.orders")


class OrderManager:
    def __init__(self, client: BinanceFuturesClient | None):
        self.client = client

    def place_order(self, request: OrderRequest, dry_run: bool = False) -> dict[str, Any]:
        """
        Place an order on Binance Futures Testnet.

        Returns a dict with keys: success, request, response (or error).
        Never raises -- callers get a structured result so the CLI can
        decide how to present success vs. failure.
        """
        params = self._build_api_params(request)

        logger.info(
            "order_request",
            extra={"extra_data": {"dry_run": dry_run, **params}},
        )

        if dry_run:
            fake_response = {
                "orderId": "DRY-RUN",
                "status": "NOT_SENT",
                "executedQty": "0",
                "avgPrice": "0",
                "note": "dry_run=True, no API call was made",
            }
            logger.info("order_response", extra={"extra_data": fake_response})
            return {"success": True, "request": params, "response": fake_response, "dry_run": True}

        if self.client is None:
            error = "A Binance client is required unless dry_run=True."
            logger.error("order_failed", extra={"extra_data": {"error": error}})
            return {"success": False, "request": params, "error": error, "dry_run": False}

        try:
            response = self.client.create_order(**params)
            logger.info("order_response", extra={"extra_data": response})
            return {"success": True, "request": params, "response": response, "dry_run": False}

        except (APIError, NetworkError) as exc:
            error_data = {"error": str(exc)}
            if isinstance(exc, APIError) and exc.code is not None:
                error_data["code"] = exc.code
            logger.error("order_failed", extra={"extra_data": error_data})
            return {"success": False, "request": params, **error_data, "dry_run": False}

        except TradingBotError as exc:  # pragma: no cover - safety net
            logger.error("order_failed_unexpected", extra={"extra_data": {"error": str(exc)}})
            return {"success": False, "request": params, "error": str(exc), "dry_run": False}

    @staticmethod
    def _build_api_params(request: OrderRequest) -> dict[str, Any]:
        """Translate our internal OrderRequest into Binance Futures API kwargs."""
        params: dict[str, Any] = {
            "symbol": request.symbol,
            "side": request.side,
            "type": request.order_type,
            "quantity": request.quantity,
        }

        if request.order_type == "LIMIT":
            params["price"] = request.price
            params["timeInForce"] = request.time_in_force

        elif request.order_type == "STOP":
            # Binance Futures "STOP" = stop-limit: needs both price and stopPrice.
            params["price"] = request.price
            params["stopPrice"] = request.stop_price
            params["timeInForce"] = request.time_in_force

        return params


def format_request_summary(request: OrderRequest) -> str:
    d = request.as_summary_dict()
    lines = [f"  {k:<12}: {v}" for k, v in d.items()]
    return "Order Request\n" + "\n".join(lines)


def format_response_summary(result: dict[str, Any]) -> str:
    if not result["success"]:
        lines = [f"  error       : {result['error']}"]
        if result.get("code") is not None:
            lines.append(f"  code        : {result['code']}")
        return "Order FAILED\n" + "\n".join(lines)

    resp = result["response"]
    lines = [
        f"  orderId     : {resp.get('orderId')}",
        f"  status      : {resp.get('status')}",
        f"  executedQty : {resp.get('executedQty', 'n/a')}",
        f"  avgPrice    : {resp.get('avgPrice', 'n/a')}",
    ]
    header = "Order Response (DRY RUN)" if result.get("dry_run") else "Order Response"
    return f"{header}\n" + "\n".join(lines)
