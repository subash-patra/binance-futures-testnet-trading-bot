"""
Thin wrapper around python-binance's Client, scoped to USDT-M Futures
Testnet order placement.

Why a wrapper instead of using `binance.Client` directly everywhere:
  * Isolates the third-party SDK behind our own interface -> if Binance
    changes the SDK, or we later swap to raw REST calls, only this file
    changes.
  * Centralizes retry logic and exception translation so every caller
    gets consistent behavior.
  * NOTE on a common gotcha: python-binance's `testnet=True` flag reliably
    redirects the *spot* API but historically has been inconsistent about
    redirecting the *futures* API base URL depending on SDK version. We
    explicitly force `FUTURES_URL` to the testnet host below so this bot
    works regardless of which python-binance version is installed.
"""

from __future__ import annotations

import logging
import time
from typing import Any

from binance.client import Client
from binance.exceptions import BinanceAPIException, BinanceRequestException
from requests.exceptions import ConnectionError as RequestsConnectionError
from requests.exceptions import Timeout as RequestsTimeout

from bot.exceptions import APIError, NetworkError

FUTURES_TESTNET_URL = "https://testnet.binancefuture.com/fapi"

logger = logging.getLogger("trading_bot.client")


class BinanceFuturesClient:
    """Wraps binance.Client for USDT-M Futures Testnet order operations."""

    def __init__(
        self,
        api_key: str,
        api_secret: str,
        testnet: bool = True,
        max_retries: int = 3,
        retry_backoff_seconds: float = 1.0,
    ):
        if not api_key or not api_secret:
            raise ValueError(
                "API key/secret are required. Set BINANCE_API_KEY and "
                "BINANCE_API_SECRET (e.g. via a .env file)."
            )

        self._client = Client(api_key, api_secret, testnet=testnet)

        if testnet:
            # Force the futures base URL to testnet explicitly -- see
            # module docstring for why this can't be trusted to the
            # `testnet=True` kwarg alone across SDK versions.
            self._client.FUTURES_URL = FUTURES_TESTNET_URL

        self.max_retries = max_retries
        self.retry_backoff_seconds = retry_backoff_seconds

    def ping(self) -> bool:
        """Lightweight connectivity check."""
        self._client.futures_ping()
        return True

    def get_account_balance(self) -> list[dict[str, Any]]:
        return self._client.futures_account_balance()

    def create_order(self, **params: Any) -> dict[str, Any]:
        """
        Place a futures order, with retry-on-network-error and
        translated exceptions (APIError vs NetworkError).

        `params` are passed straight through to
        `Client.futures_create_order`, e.g.:
            symbol="BTCUSDT", side="BUY", type="MARKET", quantity=0.01
        """
        last_exc: Exception | None = None

        for attempt in range(1, self.max_retries + 1):
            try:
                return self._client.futures_create_order(**params)

            except BinanceAPIException as exc:
                # A well-formed error FROM Binance (bad symbol, insufficient
                # margin, precision error, etc.) -- retrying won't help,
                # so fail fast with a clear message.
                raise APIError(f"Binance API rejected the order: {exc.message}", code=exc.code) from exc

            except BinanceRequestException as exc:
                raise APIError(f"Malformed request/response: {exc}") from exc

            except (RequestsConnectionError, RequestsTimeout) as exc:
                # Transient network issue -- worth a retry with backoff.
                last_exc = exc
                logger.warning(
                    "Network error on attempt %s/%s: %s", attempt, self.max_retries, exc
                )
                if attempt < self.max_retries:
                    time.sleep(self.retry_backoff_seconds * attempt)
                    continue
                raise NetworkError(
                    f"Network error after {self.max_retries} attempts: {exc}"
                ) from exc

        # Should be unreachable, but keeps type checkers happy.
        raise NetworkError(f"Order failed after retries: {last_exc}")
