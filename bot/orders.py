from typing import Optional

from .client import BinanceClient, BinanceAPIError
from .validators import validate_order, ValidationError
from .logging_config import get_logger

logger = get_logger(__name__)


def place_order(
    client: BinanceClient,
    symbol: str,
    side: str,
    order_type: str,
    quantity: float,
    price: Optional[float] = None,
    stop_price: Optional[float] = None,
    time_in_force: str = "GTC",
) -> dict:
    order = validate_order(symbol, side, order_type, quantity, price, stop_price, time_in_force)

    params = {
        "symbol": order.symbol,
        "side": order.side,
        "type": order.order_type,
        "quantity": order.quantity,
    }

    if order.order_type == "LIMIT":
        params["price"] = order.price
        params["timeInForce"] = order.time_in_force

    if order.order_type == "STOP_MARKET":
        params["stopPrice"] = order.stop_price

    logger.info(
        "Placing %s %s order | %s",
        order.side, order.order_type,
        order.model_dump(exclude_none=True, exclude={"side", "order_type"}),
    )

    try:
        response = client.place_order(**params)
    except BinanceAPIError as exc:
        logger.error("Order failed — Binance API error %s: %s", exc.code, exc.message)
        raise
    except (ConnectionError, TimeoutError) as exc:
        logger.error("Order failed — network error: %s", exc)
        raise

    logger.info(
        "Order placed successfully | orderId=%s status=%s executedQty=%s avgPrice=%s",
        response.get("orderId"),
        response.get("status"),
        response.get("executedQty"),
        response.get("avgPrice"),
    )

    return response
