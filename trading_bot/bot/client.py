import hashlib
import hmac
import json
import logging
import os
import time
from typing import Any, Dict, Optional

import requests

logger = logging.getLogger("trading_bot.system")


class BinanceAPIError(Exception):
    pass


class BinanceClient:
    """REST API wrapper for Binance Futures Testnet."""

    def __init__(self, api_key: str, api_secret: str, base_url: Optional[str] = None) -> None:
        self.api_key = api_key
        self.api_secret = api_secret.encode("utf-8")
        self.base_url = base_url or os.getenv("BINANCE_BASE_URL", "https://testnet.binancefuture.com")
        self.session = requests.Session()
        self.session.headers.update({"X-MBX-APIKEY": self.api_key, "Content-Type": "application/json"})

    def _sign_payload(self, params: Dict[str, Any]) -> Dict[str, Any]:
        payload = {k: v for k, v in params.items() if v is not None}
        payload["timestamp"] = int(time.time() * 1000)
        query_string = "&".join([f"{k}={payload[k]}" for k in sorted(payload)])
        payload["signature"] = hmac.new(self.api_secret, query_string.encode("utf-8"), hashlib.sha256).hexdigest()
        return payload

    def _request(self, method: str, path: str, params: Optional[Dict[str, Any]] = None, signed: bool = False) -> Dict[str, Any]:
        params = params or {}
        if signed:
            params = self._sign_payload(params)

        url = f"{self.base_url}{path}"
        logger.debug("Binance request %s %s %s", method, url, params)

        try:
            response = self.session.request(method, url, params=params, timeout=15)
            data = response.json()
            if not response.ok:
                raise BinanceAPIError(data.get("msg", response.text))
            logger.debug("Binance response %s", data)
            return data
        except ValueError as exc:
            raise BinanceAPIError("Invalid JSON response from Binance") from exc
        except requests.RequestException as exc:
            raise BinanceAPIError(str(exc)) from exc

    def ping(self) -> bool:
        self._request("GET", "/fapi/v1/ping")
        return True

    def get_account_info(self) -> Dict[str, Any]:
        return self._request("GET", "/fapi/v2/account", signed=True)

    def get_balance(self) -> Dict[str, Any]:
        return self._request("GET", "/fapi/v2/balance", signed=True)

    def get_position(self, symbol: str) -> Dict[str, Any]:
        return self._request("GET", "/fapi/v2/positionRisk", signed=True, params={"symbol": symbol})

    def get_order_status(self, symbol: str, order_id: Optional[int] = None, orig_client_order_id: Optional[str] = None) -> Dict[str, Any]:
        params = {"symbol": symbol, "orderId": order_id, "origClientOrderId": orig_client_order_id}
        return self._request("GET", "/fapi/v1/order", signed=True, params=params)

    def get_open_orders(self, symbol: Optional[str] = None) -> Any:
        params = {"symbol": symbol} if symbol else {}
        return self._request("GET", "/fapi/v1/openOrders", signed=True, params=params)

    def create_order(self, symbol: str, side: str, order_type: str, quantity: float, price: Optional[float] = None, stop_price: Optional[float] = None, activation_price: Optional[float] = None, callback_rate: Optional[float] = None, reduce_only: bool = False, time_in_force: str = "GTC", close_position: bool = False, new_client_order_id: Optional[str] = None, working_type: Optional[str] = None) -> Dict[str, Any]:
        params = {
            "symbol": symbol,
            "side": side,
            "type": order_type,
            "quantity": quantity,
            "price": price,
            "stopPrice": stop_price,
            "activationPrice": activation_price,
            "callbackRate": callback_rate,
            "timeInForce": time_in_force,
            "reduceOnly": str(reduce_only).lower(),
            "closePosition": str(close_position).lower() if close_position else None,
            "newClientOrderId": new_client_order_id,
            "workingType": working_type,
        }
        return self._request("POST", "/fapi/v1/order", signed=True, params=params)

    def cancel_order(self, symbol: str, order_id: Optional[int] = None, orig_client_order_id: Optional[str] = None) -> Dict[str, Any]:
        params = {"symbol": symbol, "orderId": order_id, "origClientOrderId": orig_client_order_id}
        return self._request("DELETE", "/fapi/v1/order", signed=True, params=params)

    def set_leverage(self, symbol: str, leverage: int) -> Dict[str, Any]:
        return self._request("POST", "/fapi/v1/leverage", signed=True, params={"symbol": symbol, "leverage": leverage})

    def get_exchange_info(self) -> Dict[str, Any]:
        return self._request("GET", "/fapi/v1/exchangeInfo")
