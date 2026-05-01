from typing import Optional, Literal
from pydantic import BaseModel, Field, field_validator, model_validator
from pydantic import ValidationError as PydanticValidationError

from .logging_config import get_logger

logger = get_logger(__name__)


class ValidationError(Exception):
    pass


class OrderRequest(BaseModel):
    symbol: str
    side: Literal["BUY", "SELL"]
    order_type: Literal["MARKET", "LIMIT", "STOP_MARKET"]
    quantity: float = Field(gt=0, description="Order quantity, must be > 0")
    price: Optional[float] = Field(default=None, gt=0, description="Required for LIMIT orders")
    stop_price: Optional[float] = Field(default=None, gt=0, description="Required for STOP_MARKET orders")
    time_in_force: Literal["GTC", "IOC", "FOK"] = "GTC"

    @field_validator("symbol")
    @classmethod
    def symbol_must_be_alphanumeric(cls, v: str) -> str:
        if not v.isalnum():
            raise ValueError("Symbol must be alphanumeric (e.g. BTCUSDT)")
        return v.upper()

    @field_validator("side", "order_type", mode="before")
    @classmethod
    def uppercase_strings(cls, v: str) -> str:
        return v.upper()

    @model_validator(mode="after")
    def validate_order_type_requirements(self) -> "OrderRequest":
        if self.order_type == "LIMIT" and self.price is None:
            raise ValueError("price is required for LIMIT orders")
        if self.order_type == "STOP_MARKET" and self.stop_price is None:
            raise ValueError("stop_price is required for STOP_MARKET orders")
        return self


def validate_order(
    symbol: str,
    side: str,
    order_type: str,
    quantity: float,
    price: Optional[float] = None,
    stop_price: Optional[float] = None,
    time_in_force: str = "GTC",
) -> OrderRequest:
    try:
        order = OrderRequest(
            symbol=symbol,
            side=side,
            order_type=order_type,
            quantity=quantity,
            price=price,
            stop_price=stop_price,
            time_in_force=time_in_force,
        )
        logger.debug(
            "Validation passed: %s",
            order.model_dump(exclude_none=True),
        )
        return order

    except PydanticValidationError as exc:
        messages = [
            f"{e['loc'][0]}: {e['msg']}" if e["loc"] else e["msg"]
            for e in exc.errors()
        ]
        for msg in messages:
            logger.error("Validation error — %s", msg)
        raise ValidationError("\n".join(messages)) from exc
