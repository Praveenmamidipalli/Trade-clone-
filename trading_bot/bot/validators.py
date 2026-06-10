import re
from enum import Enum
from typing import Optional


class ValidationError(Exception):
    """Custom exception for validation failures."""


class Side(str, Enum):
    BUY = "BUY"
    SELL = "SELL"


class OrderType(str, Enum):
    MARKET = "MARKET"
    LIMIT = "LIMIT"
    STOP_MARKET = "STOP_MARKET"
    TAKE_PROFIT_MARKET = "TAKE_PROFIT_MARKET"
    TRAILING_STOP_MARKET = "TRAILING_STOP_MARKET"


class StrategyType(str, Enum):
    MA_CROSSOVER = "ma-crossover"
    RSI = "rsi"


class OrderValidator:
    SYMBOL_PATTERN = re.compile(r"^[A-Z0-9]{6,12}$")

    @staticmethod
    def validate_symbol(symbol: str) -> str:
        if not symbol or not OrderValidator.SYMBOL_PATTERN.match(symbol):
            raise ValidationError("Symbol must be uppercase alphanumeric, e.g. BTCUSDT")
        return symbol

    @staticmethod
    def validate_side(side: str) -> str:
        try:
            return Side(side.upper()).value
        except ValueError:
            raise ValidationError("Side must be BUY or SELL")

    @staticmethod
    def validate_order_type(order_type: str) -> str:
        try:
            return OrderType(order_type.upper()).value
        except ValueError:
            raise ValidationError("Invalid order type")

    @staticmethod
    def validate_quantity(quantity: float) -> float:
        if quantity <= 0:
            raise ValidationError("Quantity must be a positive number")
        return quantity

    @staticmethod
    def validate_price(price: Optional[float], order_type: str) -> Optional[float]:
        if order_type == OrderType.LIMIT.value and (price is None or price <= 0):
            raise ValidationError("Limit orders require a positive price")
        if price is not None and price <= 0:
            raise ValidationError("Price must be positive")
        return price

    @staticmethod
    def validate_leverage(leverage: int, max_leverage: int = 125) -> int:
        if leverage < 1 or leverage > max_leverage:
            raise ValidationError(f"Leverage must be between 1 and {max_leverage}")
        return leverage

    @staticmethod
    def validate_risk(risk_pct: float) -> float:
        if risk_pct <= 0 or risk_pct > 100:
            raise ValidationError("Risk percent must be between 0 and 100")
        return risk_pct

    @staticmethod
    def validate_stop_take_prices(entry_price: float, stop_price: Optional[float], take_profit_price: Optional[float], side: str) -> None:
        if stop_price is None and take_profit_price is None:
            raise ValidationError("Stop-loss or take-profit price must be provided")
        if stop_price is not None:
            if side == Side.BUY.value and stop_price >= entry_price:
                raise ValidationError("Stop-loss for BUY must be below entry price")
            if side == Side.SELL.value and stop_price <= entry_price:
                raise ValidationError("Stop-loss for SELL must be above entry price")
        if take_profit_price is not None:
            if side == Side.BUY.value and take_profit_price <= entry_price:
                raise ValidationError("Take-profit for BUY must be above entry price")
            if side == Side.SELL.value and take_profit_price >= entry_price:
                raise ValidationError("Take-profit for SELL must be below entry price")
