#!/usr/bin/env python3
"""
cli.py - Command-line entry point for the Binance Futures Testnet trading bot.

Usage examples
--------------
# Market BUY without API keys (simulation mode)
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001

# Market BUY with API keys
python cli.py --api-key KEY --api-secret SECRET \
    --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001

# Limit SELL
python cli.py --api-key KEY --api-secret SECRET \
    --symbol ETHUSDT --side SELL --type LIMIT --quantity 0.01 --price 3000

# Stop-Limit BUY
python cli.py --api-key KEY --api-secret SECRET \
    --symbol BTCUSDT --side BUY --type STOP_LIMIT \
    --quantity 0.001 --price 65000 --stop-price 64800

# Use env vars instead of flags (recommended for real orders):
# export BINANCE_API_KEY=...
# export BINANCE_API_SECRET=...
"""

from __future__ import annotations

import argparse
import os
import sys

from bot.client import BinanceAPIError, BinanceClient
from bot.logging_config import setup_logger
from bot.orders import format_order_response, format_order_summary, place_order
from bot.validators import ValidationError, validate_all

logger = setup_logger("trading_bot.cli")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading_bot",
        description="Binance Futures Testnet - place or simulate Market / Limit / Stop-Limit orders",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )

    creds = parser.add_argument_group("API credentials")
    creds.add_argument(
        "--api-key",
        default=os.getenv("BINANCE_API_KEY"),
        help="Binance API key (or set BINANCE_API_KEY env var)",
    )
    creds.add_argument(
        "--api-secret",
        default=os.getenv("BINANCE_API_SECRET"),
        help="Binance API secret (or set BINANCE_API_SECRET env var)",
    )

    order = parser.add_argument_group("Order parameters")
    order.add_argument("--symbol", help="Trading pair, e.g. BTCUSDT")
    order.add_argument(
        "--side",
        choices=["BUY", "SELL"],
        type=str.upper,
        help="Order side",
    )
    order.add_argument(
        "--type",
        dest="order_type",
        choices=["MARKET", "LIMIT", "STOP_LIMIT"],
        type=str.upper,
        help="Order type",
    )
    order.add_argument("--quantity", type=float, help="Order quantity")
    order.add_argument(
        "--price",
        type=float,
        default=None,
        help="Limit price (required for LIMIT / STOP_LIMIT)",
    )
    order.add_argument(
        "--stop-price",
        dest="stop_price",
        type=float,
        default=None,
        help="Stop trigger price (required for STOP_LIMIT)",
    )

    return parser


def _print_banner() -> None:
    print(
        "\n"
        "+----------------------------------------------+\n"
        "|   Binance Futures Testnet - Trading Bot      |\n"
        "+----------------------------------------------+\n"
    )


def _prompt_if_missing(value: object, prompt: str) -> str:
    """Return the provided value or ask the user for it interactively."""
    if value not in (None, ""):
        return str(value)
    return input(prompt).strip()


def _collect_missing_args(args: argparse.Namespace) -> argparse.Namespace:
    """Allow running the CLI with no flags by collecting inputs interactively."""
    args.symbol = _prompt_if_missing(args.symbol, "Symbol (e.g. BTCUSDT): ")
    args.side = _prompt_if_missing(args.side, "Side (BUY/SELL): ").upper()
    args.order_type = _prompt_if_missing(
        args.order_type,
        "Order type (MARKET/LIMIT/STOP_LIMIT): ",
    ).upper()
    args.quantity = _prompt_if_missing(args.quantity, "Quantity: ")

    if args.order_type in {"LIMIT", "STOP_LIMIT"} and args.price is None:
        args.price = _prompt_if_missing(args.price, "Price: ")

    if args.order_type == "STOP_LIMIT" and args.stop_price is None:
        args.stop_price = _prompt_if_missing(args.stop_price, "Stop price: ")

    return args


def _build_simulated_response(params: dict) -> dict:
    """Create a fake response so the CLI works without API credentials."""
    status = "FILLED" if params["order_type"] == "MARKET" else "SIMULATED"
    return {
        "orderId": "SIMULATED-ORDER",
        "clientOrderId": "local-preview",
        "symbol": params["symbol"],
        "side": params["side"],
        "type": params["order_type"],
        "status": status,
        "origQty": params["quantity"],
        "executedQty": params["quantity"] if status == "FILLED" else 0,
        "avgPrice": params["price"] if params["price"] is not None else "N/A",
        "price": params["price"] if params["price"] is not None else "MARKET",
        "updateTime": "local-run",
    }


def _print_text(text: str) -> None:
    """Print safely on Windows consoles that do not support box-drawing chars."""
    safe_text = "".join(char if ord(char) < 128 else "-" for char in text)
    print(safe_text)


def main() -> int:
    _print_banner()
    parser = build_parser()
    args = parser.parse_args()
    args = _collect_missing_args(args)

    try:
        params = validate_all(
            symbol=args.symbol,
            side=args.side,
            order_type=args.order_type,
            quantity=args.quantity,
            price=args.price,
            stop_price=args.stop_price,
        )
    except ValidationError as exc:
        logger.error("Validation failed: %s", exc)
        print(f"\n[ERROR] {exc}\n")
        return 1

    _print_text(format_order_summary(params))

    if not args.api_key or not args.api_secret:
        logger.info("No API credentials supplied; running in local simulation mode.")
        response = _build_simulated_response(params)
        print("\n[INFO] No API key/secret found. Simulating order locally.\n")
        _print_text(format_order_response(response))
        print(
            f"[SUCCESS] Simulated order created! ID = {response.get('orderId')}  "
            f"Status = {response.get('status')}\n"
        )
        return 0

    client = BinanceClient(api_key=args.api_key, api_secret=args.api_secret)

    try:
        response = place_order(
            client=client,
            symbol=params["symbol"],
            side=params["side"],
            order_type=params["order_type"],
            quantity=params["quantity"],
            price=params["price"],
            stop_price=params["stop_price"],
        )
    except ValidationError as exc:
        logger.error("Validation error: %s", exc)
        print(f"\n[ERROR] Validation error: {exc}\n")
        return 1
    except BinanceAPIError as exc:
        logger.error("API error: %s", exc)
        print(f"\n[FAILED] Binance API error {exc.code}: {exc.msg}\n")
        return 1
    except ConnectionError as exc:
        logger.error("Connection error: %s", exc)
        print(f"\n[FAILED] Could not reach Binance: {exc}\n")
        return 1
    except TimeoutError as exc:
        logger.error("Timeout: %s", exc)
        print(f"\n[FAILED] Request timed out: {exc}\n")
        return 1

    _print_text(format_order_response(response))
    print(f"[SUCCESS] Order placed! ID = {response.get('orderId')}  Status = {response.get('status')}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
