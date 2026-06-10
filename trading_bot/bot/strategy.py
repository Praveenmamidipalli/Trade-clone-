import logging
from abc import ABC, abstractmethod
from enum import Enum
from typing import Callable, Dict, List

import numpy as np
import pandas as pd

logger = logging.getLogger("trading_bot.system")


class Signal(str, Enum):
    BUY = "BUY"
    SELL = "SELL"
    HOLD = "HOLD"


class Strategy(ABC):
    """Base strategy interface for signal generation."""

    @abstractmethod
    def generate_signal(self, data: pd.DataFrame, index: int) -> Signal:
        pass

    @abstractmethod
    def required_columns(self) -> List[str]:
        pass


class MovingAverageCrossoverStrategy(Strategy):
    def __init__(self, short_window: int = 9, long_window: int = 21) -> None:
        self.short_window = short_window
        self.long_window = long_window

    def required_columns(self) -> List[str]:
        return ["close"]

    def generate_signal(self, data: pd.DataFrame, index: int) -> Signal:
        if index < self.long_window + 1:
            return Signal.HOLD

        short_sma = data["close"].iloc[index - self.short_window:index].mean()
        long_sma = data["close"].iloc[index - self.long_window:index].mean()
        prev_short = data["close"].iloc[index - self.short_window - 1:index - 1].mean()
        prev_long = data["close"].iloc[index - self.long_window - 1:index - 1].mean()

        logger.debug("MA crossover %s %s %s %s", index, short_sma, long_sma, data.index[index])

        if prev_short <= prev_long and short_sma > long_sma:
            return Signal.BUY
        if prev_short >= prev_long and short_sma < long_sma:
            return Signal.SELL
        return Signal.HOLD


class RSIStrategy(Strategy):
    def __init__(self, window: int = 14, oversold: float = 30.0, overbought: float = 70.0) -> None:
        self.window = window
        self.oversold = oversold
        self.overbought = overbought

    def required_columns(self) -> List[str]:
        return ["close"]

    @staticmethod
    def _rsi(series: pd.Series, window: int) -> pd.Series:
        delta = series.diff().dropna()
        gain = delta.where(delta > 0, 0.0)
        loss = -delta.where(delta < 0, 0.0)
        avg_gain = gain.rolling(window=window, min_periods=window).mean()
        avg_loss = loss.rolling(window=window, min_periods=window).mean()
        rs = avg_gain / avg_loss.replace(0, np.nan)
        return 100 - (100 / (1 + rs))

    def generate_signal(self, data: pd.DataFrame, index: int) -> Signal:
        if index < self.window + 1:
            return Signal.HOLD

        rsi_values = self._rsi(data["close"], self.window)
        rsi = rsi_values.iloc[index]
        prev_rsi = rsi_values.iloc[index - 1]

        logger.debug("RSI signal %s %s %s", index, rsi, prev_rsi)

        if prev_rsi <= self.oversold and rsi > self.oversold:
            return Signal.BUY
        if prev_rsi >= self.overbought and rsi < self.overbought:
            return Signal.SELL
        return Signal.HOLD


class StrategyEngine:
    def __init__(self, strategy: Strategy, symbol: str, order_callback: Callable[[str, Signal, float, pd.DataFrame], None]) -> None:
        self.strategy = strategy
        self.symbol = symbol
        self.order_callback = order_callback
        self.history: List[Dict[str, float]] = []

    def warmup_period(self) -> int:
        return max(getattr(self.strategy, "long_window", 0), getattr(self.strategy, "window", 0)) + 1

    def update_price(self, price: float, timestamp: int) -> None:
        self.history.append({"timestamp": timestamp, "close": price})
        if len(self.history) < self.warmup_period():
            return

        df = pd.DataFrame(self.history)
        signal = self.strategy.generate_signal(df, len(df) - 1)
        logger.info("Strategy %s generated signal %s for %s at %s", type(self.strategy).__name__, signal, self.symbol, price)

        if signal != Signal.HOLD:
            self.order_callback(self.symbol, signal, price, df)
