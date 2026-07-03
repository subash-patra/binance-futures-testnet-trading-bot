#!/usr/bin/env python3
"""
CLI entry point for the Binance Futures Testnet trading bot.

Examples
--------
Market order:
    python cli.py trade --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01

Limit order:
    python cli.py trade --symbol BTCUSDT --side SELL --type LIMIT \\
        --quantity 0.01 --price 70000 --time-in-force GTC

Stop-limit order (bonus order type):
    python cli.py trade --symbol BTCUSDT --side SELL --type STOP \\
        --quantity 0.01 --price 59000 --stop-price 59500

Check testnet futures balance:
    python cli.py balance

Guided, menu-driven mode (bonus UX):
    python cli.py interactive
"""

from __future__ import annotations

import os
import sys

import click
from dotenv import load_dotenv

from bot.client import BinanceFuturesClient
from bot.exceptions import TradingBotError, ValidationError
from bot.logging_config import setup_logging
from bot.orders import OrderManager, format_request_summary, format_response_summary
from bot.validators import build_order_request

load_dotenv()
logger = setup_logging()


def _get_client() -> BinanceFuturesClient:
    api_key = os.getenv("BINANCE_API_KEY", "")
    api_secret = os.getenv("BINANCE_API_SECRET", "")
    return BinanceFuturesClient(api_key, api_secret, testnet=True)


@click.group()
def cli():
    """Simplified Binance Futures Testnet trading bot."""


@cli.command()
@click.option("--symbol", required=True, help="Trading pair, e.g. BTCUSDT")
@click.option("--side", required=True, type=click.Choice(["BUY", "SELL"], case_sensitive=False))
@click.option(
    "--type", "order_type", required=True,
    type=click.Choice(["MARKET", "LIMIT", "STOP"], case_sensitive=False),
    help="STOP places a stop-limit order (bonus order type).",
)
@click.option("--quantity", required=True, help="Order quantity, e.g. 0.01")
@click.option("--price", default=None, help="Required for LIMIT and STOP orders.")
@click.option("--stop-price", default=None, help="Required for STOP orders.")
@click.option("--time-in-force", default="GTC", show_default=True,
              type=click.Choice(["GTC", "IOC", "FOK"], case_sensitive=False))
@click.option("--dry-run", is_flag=True, default=False,
              help="Validate and log the request without calling the API.")
def trade(symbol, side, order_type, quantity, price, stop_price, time_in_force, dry_run):
    """Place a MARKET, LIMIT, or STOP (stop-limit) order."""
    try:
        request = build_order_request(
            symbol=symbol, side=side, order_type=order_type, quantity=quantity,
            price=price, stop_price=stop_price, time_in_force=time_in_force,
        )
    except ValidationError as exc:
        click.secho(f"Invalid input: {exc}", fg="red", err=True)
        sys.exit(1)

    click.secho(format_request_summary(request), fg="cyan")

    try:
        client = _get_client() if not dry_run else None
    except (ValueError, TradingBotError) as exc:
        click.secho(f"Setup error: {exc}", fg="red", err=True)
        sys.exit(1)

    manager = OrderManager(client)
    result = manager.place_order(request, dry_run=dry_run)

    color = "green" if result["success"] else "red"
    click.secho(format_response_summary(result), fg=color)

    if not result["success"]:
        sys.exit(1)
    click.secho("\nOK: Order completed successfully.", fg="green", bold=True)


@cli.command()
def balance():
    """Show USDT-M futures testnet account balances."""
    try:
        client = _get_client()
        balances = client.get_account_balance()
    except TradingBotError as exc:
        click.secho(f"Error fetching balance: {exc}", fg="red", err=True)
        sys.exit(1)

    for b in balances:
        if float(b.get("balance", 0)) > 0:
            click.echo(f"  {b['asset']:<6} balance={b['balance']}  available={b['availableBalance']}")


@cli.command()
def interactive():
    """Guided, menu-driven order placement (bonus enhanced CLI UX)."""
    click.secho("=== Binance Futures Testnet Trading Bot (interactive) ===", bold=True)

    symbol = click.prompt("Symbol", default="BTCUSDT").strip().upper()
    side = click.prompt("Side", type=click.Choice(["BUY", "SELL"]), default="BUY")
    order_type = click.prompt(
        "Order type", type=click.Choice(["MARKET", "LIMIT", "STOP"]), default="MARKET"
    )
    quantity = click.prompt("Quantity", default="0.01")

    price = None
    stop_price = None
    if order_type in ("LIMIT", "STOP"):
        price = click.prompt("Price")
    if order_type == "STOP":
        stop_price = click.prompt("Stop price (trigger)")

    tif = "GTC"
    if order_type in ("LIMIT", "STOP"):
        tif = click.prompt(
            "Time in force", type=click.Choice(["GTC", "IOC", "FOK"]), default="GTC"
        )

    try:
        request = build_order_request(
            symbol=symbol, side=side, order_type=order_type, quantity=quantity,
            price=price, stop_price=stop_price, time_in_force=tif,
        )
    except ValidationError as exc:
        click.secho(f"Invalid input: {exc}", fg="red", err=True)
        sys.exit(1)

    click.secho("\n" + format_request_summary(request), fg="cyan")
    if not click.confirm("Submit this order to Binance Futures Testnet?", default=True):
        click.echo("Cancelled.")
        return

    try:
        client = _get_client()
    except (ValueError, TradingBotError) as exc:
        click.secho(f"Setup error: {exc}", fg="red", err=True)
        sys.exit(1)

    manager = OrderManager(client)
    result = manager.place_order(request, dry_run=False)

    color = "green" if result["success"] else "red"
    click.secho("\n" + format_response_summary(result), fg=color)


if __name__ == "__main__":
    cli()
