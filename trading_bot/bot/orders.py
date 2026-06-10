import logging
import threading
import time
from typing import Any, Dict, Optional

from .client import BinanceAPIError, BinanceClient
from .logging_config import get_logger
from .risk import RiskManager
from .validators import OrderType, OrderValidator, Side, ValidationError

logger = logging.getLogger("trading_bot.system")
trade_logger = logging.getLogger("trading_bot.trade")


class OrderExecutionError(Exception):
    pass


class OrderManager:
    """Order execution manager for Binance Futures orders."""

    def __init__(self, client: BinanceClient, risk_manager: RiskManager) -> None:
        self.client = client
        self.risk_manager = risk_manager

    def place_market_order(self, symbol: str, side: str, quantity: float) -> Dict[str, Any]:
        symbol = OrderValidator.validate_symbol(symbol)
        side = OrderValidator.validate_side(side)
        quantity = OrderValidator.validate_quantity(quantity)

        return self._send_order(symbol, side, OrderType.MARKET.value, quantity)

    def place_limit_order(self, symbol: str, side: str, quantity: float, price: float) -> Dict[str, Any]:
        symbol = OrderValidator.validate_symbol(symbol)
        side = OrderValidator.validate_side(side)
        quantity = OrderValidator.validate_quantity(quantity)
        price = OrderValidator.validate_price(price, OrderType.LIMIT.value)

        return self._send_order(symbol, side, OrderType.LIMIT.value, quantity, price=price)

    def place_stop_loss_order(self, symbol: str, side: str, quantity: float, stop_price: float) -> Dict[str, Any]:
        symbol = OrderValidator.validate_symbol(symbol)
        side = OrderValidator.validate_side(side)
        quantity = OrderValidator.validate_quantity(quantity)
        stop_price = OrderValidator.validate_price(stop_price, OrderType.STOP_MARKET.value)

        return self._send_order(
            symbol,
            side,
            OrderType.STOP_MARKET.value,
            quantity,
            stop_price=stop_price,
            working_type="CONTRACT_PRICE",
        )

    def place_take_profit_order(self, symbol: str, side: str, quantity: float, take_profit_price: float) -> Dict[str, Any]:
        symbol = OrderValidator.validate_symbol(symbol)
        side = OrderValidator.validate_side(side)
        quantity = OrderValidator.validate_quantity(quantity)
        take_profit_price = OrderValidator.validate_price(take_profit_price, OrderType.TAKE_PROFIT_MARKET.value)

        return self._send_order(
            symbol,
            side,
            OrderType.TAKE_PROFIT_MARKET.value,
            quantity,
            stop_price=take_profit_price,
            working_type="CONTRACT_PRICE",
        )

    def place_trailing_stop_order(self, symbol: str, side: str, quantity: float, activation_price: float, callback_rate: float) -> Dict[str, Any]:
        symbol = OrderValidator.validate_symbol(symbol)
        side = OrderValidator.validate_side(side)
        quantity = OrderValidator.validate_quantity(quantity)
        if activation_price <= 0 or callback_rate <= 0:
            raise ValidationError("Activation price and callback rate must be positive")

        return self._send_order(
            symbol,
            side,
            OrderType.TRAILING_STOP_MARKET.value,
            quantity,
            activation_price=activation_price,
            callback_rate=callback_rate,
            working_type="CONTRACT_PRICE",
        )

    def place_oco_order(self, symbol: str, side: str, quantity: float, stop_price: float, take_profit_price: float, entry_price: float) -> Dict[str, Any]:
        symbol = OrderValidator.validate_symbol(symbol)
        side = OrderValidator.validate_side(side)
        quantity = OrderValidator.validate_quantity(quantity)
        OrderValidator.validate_stop_take_prices(entry_price, stop_price, take_profit_price, side)

        stop_side = Side.SELL.value if side == Side.BUY.value else Side.BUY.value
        stop_order = self.place_stop_loss_order(symbol, stop_side, quantity, stop_price)
        take_profit_order = self.place_take_profit_order(symbol, stop_side, quantity, take_profit_price)

        thread = threading.Thread(target=self._monitor_oco, args=(symbol, stop_order, take_profit_order), daemon=True)
        thread.start()

        trade_logger.info(
            "OCO placed symbol=%s side=%s quantity=%s stop=%s take_profit=%s",
            symbol,
            side,
            quantity,
            stop_price,
            take_profit_price,
        )
        return {"stop_order": stop_order, "take_profit_order": take_profit_order}

    def _monitor_oco(self, symbol: str, stop_order: Dict[str, Any], take_profit_order: Dict[str, Any]) -> None:
        stop_id = stop_order.get("orderId")
        tp_id = take_profit_order.get("orderId")
        while True:
            try:
                stop_status = self.client.get_order_status(symbol=symbol, order_id=stop_id)
                tp_status = self.client.get_order_status(symbol=symbol, order_id=tp_id)
                if stop_status.get("status") == "FILLED":
                    self.client.cancel_order(symbol=symbol, order_id=tp_id)
                    trade_logger.info("OCO executed stop order, canceled take-profit %s", tp_id)
                    break
                if tp_status.get("status") == "FILLED":
                    self.client.cancel_order(symbol=symbol, order_id=stop_id)
                    trade_logger.info("OCO executed take-profit order, canceled stop %s", stop_id)
                    break
            except BinanceAPIError as exc:
                logger.warning("OCO monitor API issue: %s", exc)
            time.sleep(2)

    def _send_order(self, symbol: str, side: str, order_type: str, quantity: float, price: Optional[float] = None, stop_price: Optional[float] = None, activation_price: Optional[float] = None, callback_rate: Optional[float] = None, working_type: Optional[str] = None) -> Dict[str, Any]:
        try:
            order = self.client.create_order(
                symbol=symbol,
                side=side,
                order_type=order_type,
                quantity=quantity,
                price=price,
                stop_price=stop_price,
                activation_price=activation_price,
                callback_rate=callback_rate,
                working_type=working_type,
            )
            trade_logger.info("Placed order %s %s %s %s", symbol, side, order_type, order.get("orderId"))
            return order
        except BinanceAPIError as exc:
            logger.error("Order failed %s %s %s %s", symbol, side, order_type, exc)
            raise OrderExecutionError(str(exc)) from exc

    def get_order_status(self, symbol: str, order_id: int) -> Dict[str, Any]:
        return self.client.get_order_status(symbol=symbol, order_id=order_id)
