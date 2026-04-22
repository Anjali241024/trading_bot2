"""Order placement logic — bridges validated params → Binance API calls."""

from __future__ import annotations

from typing import Any

from .client import BinanceClient, BinanceAPIError
from .logging_config import setup_logger

logger = setup_logger("trading_bot.orders")


def _build_order_params(
    symbol: str,
    side: str,
    order_type: str,
    quantity: float,
    price: float | None = None,
    stop_price: float | None = None,
) -> dict:
    """Construct the raw params dict for the Binance /fapi/v1/order endpoint."""
    params: dict[str, Any] = {
        "symbol": symbol,
        "side": side,
        "quantity": quantity,
    }

    if order_type == "MARKET":
        params["type"] = "MARKET"

    elif order_type == "LIMIT":
        params["type"] = "LIMIT"
        params["price"] = price
        params["timeInForce"] = "GTC"  # Good Till Cancelled

    elif order_type == "STOP_LIMIT":
        params["type"] = "STOP"
        params["price"] = price       # limit price
        params["stopPrice"] = stop_price
        params["timeInForce"] = "GTC"

    else:
        raise ValueError(f"Unsupported order type: {order_type}")

    return params


def place_order(
    client: BinanceClient,
    symbol: str,
    side: str,
    order_type: str,
    quantity: float,
    price: float | None = None,
    stop_price: float | None = None,
) -> dict:
    """
    Place an order and return the enriched response dict.

    Raises:
        BinanceAPIError   – API rejected the order
        ConnectionError   – network unreachable
        TimeoutError      – request timed out
        ValueError        – unsupported order type (shouldn't happen after validation)
    """
    params = _build_order_params(symbol, side, order_type, quantity, price, stop_price)

    logger.info(
        "Placing %s %s order | symbol=%s qty=%s price=%s stop=%s",
        side,
        order_type,
        symbol,
        quantity,
        price,
        stop_price,
    )

    try:
        response = client.place_order(**params)
    except BinanceAPIError as exc:
        logger.error("Order rejected by Binance: %s", exc)
        raise
    except (ConnectionError, TimeoutError) as exc:
        logger.error("Network issue while placing order: %s", exc)
        raise

    logger.info(
        "Order placed successfully | orderId=%s status=%s executedQty=%s avgPrice=%s",
        response.get("orderId"),
        response.get("status"),
        response.get("executedQty"),
        response.get("avgPrice"),
    )
    return response


def format_order_summary(params: dict) -> str:
    """Return a human-readable string summarising the order request."""
    lines = [
        "─" * 50,
        "  ORDER REQUEST SUMMARY",
        "─" * 50,
        f"  Symbol    : {params['symbol']}",
        f"  Side      : {params['side']}",
        f"  Type      : {params['order_type']}",
        f"  Quantity  : {params['quantity']}",
    ]
    if params.get("price"):
        lines.append(f"  Price     : {params['price']}")
    if params.get("stop_price"):
        lines.append(f"  Stop Price: {params['stop_price']}")
    lines.append("─" * 50)
    return "\n".join(lines)


def format_order_response(response: dict) -> str:
    """Return a human-readable string summarising the order response."""
    lines = [
        "─" * 50,
        "  ORDER RESPONSE",
        "─" * 50,
        f"  Order ID    : {response.get('orderId', 'N/A')}",
        f"  Client OID  : {response.get('clientOrderId', 'N/A')}",
        f"  Symbol      : {response.get('symbol', 'N/A')}",
        f"  Side        : {response.get('side', 'N/A')}",
        f"  Type        : {response.get('type', 'N/A')}",
        f"  Status      : {response.get('status', 'N/A')}",
        f"  Orig Qty    : {response.get('origQty', 'N/A')}",
        f"  Executed Qty: {response.get('executedQty', 'N/A')}",
        f"  Avg Price   : {response.get('avgPrice', 'N/A')}",
        f"  Price       : {response.get('price', 'N/A')}",
        f"  Time        : {response.get('updateTime', 'N/A')}",
        "─" * 50,
    ]
    return "\n".join(lines)
