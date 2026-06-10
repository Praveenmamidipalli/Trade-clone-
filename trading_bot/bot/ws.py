import json
import logging
import threading
import time
from typing import Any, Callable, Dict, List, Optional

import websocket

logger = logging.getLogger("trading_bot.system")


class MarketDataFeed:
    """WebSocket-based market data feed with local price cache."""

    def __init__(self) -> None:
        self.price_cache: Dict[str, float] = {}
        self.history: Dict[str, List[Dict[str, Any]]] = {}
        self._ws_app: Optional[websocket.WebSocketApp] = None
        self._thread: Optional[threading.Thread] = None
        self._callback: Optional[Callable[[str, float, Dict[str, Any]], None]] = None
        self._running = False

    @staticmethod
    def _build_url(symbol: str) -> str:
        return f"wss://fstream.binance.com/ws/{symbol.lower()}@trade"

    def subscribe(self, symbol: str, callback: Callable[[str, float, Dict[str, Any]], None]) -> None:
        self._callback = callback
        self.history.setdefault(symbol, [])
        self._running = True

        def on_message(_, message: str) -> None:
            data = json.loads(message)
            price = float(data.get("p", 0.0))
            event_time = data.get("E")
            self.price_cache[symbol] = price
            self.history[symbol].append({"timestamp": event_time, "price": price})
            if len(self.history[symbol]) > 500:
                self.history[symbol].pop(0)
            if self._callback:
                self._callback(symbol, price, {"timestamp": event_time, "price": price})

        def on_error(_, error: Any) -> None:
            logger.warning("WebSocket error %s", error)

        def on_close(_, close_status_code: Any, close_msg: Any) -> None:
            logger.info("WebSocket closed %s %s", close_status_code, close_msg)
            self._running = False

        def on_open(_):
            logger.info("WebSocket subscription started for %s", symbol)

        def run() -> None:
            while self._running:
                try:
                    self._ws_app = websocket.WebSocketApp(self._build_url(symbol), on_message=on_message, on_error=on_error, on_close=on_close, on_open=on_open)
                    self._ws_app.run_forever(ping_interval=30, ping_timeout=10)
                except Exception as exc:
                    logger.error("WebSocket connection error: %s", exc)
                    time.sleep(5)

        self._thread = threading.Thread(target=run, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._running = False
        if self._ws_app:
            self._ws_app.close()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=5)
