"""
Custom exception hierarchy for the trading bot.

Keeping these distinct (rather than letting raw exceptions from the
Binance SDK / requests bubble up) lets the CLI layer decide how to react
to each failure category and lets the logs clearly show *why* something
failed, not just *that* it failed.
"""


class TradingBotError(Exception):
    """Base class for all trading-bot specific errors."""


class ValidationError(TradingBotError):
    """Raised when user-supplied CLI input fails validation."""


class APIError(TradingBotError):
    """
    Raised when Binance returns a well-formed error response
    (e.g. insufficient margin, bad symbol, invalid quantity precision).
    """

    def __init__(self, message: str, code: int | None = None):
        super().__init__(message)
        self.code = code


class NetworkError(TradingBotError):
    """Raised on connection failures, timeouts, or DNS errors."""
