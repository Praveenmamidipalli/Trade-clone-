import logging
from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd

from bot.strategy import Signal

logger = logging.getLogger("trading_bot.system")


@dataclass
class BacktestResult:
    trades: int
    win_rate: float
    total_return: float
    max_drawdown: float
    pnl: float
    avg_return: float


class Backtester:
    """Backtesting engine for strategy simulation."""

    def __init__(self, initial_balance: float = 10000.0, fee_pct: float = 0.0004) -> None:
        self.initial_balance = initial_balance
        self.fee_pct = fee_pct

    @staticmethod
    def load_data(csv_path: str) -> pd.DataFrame:
        data = pd.read_csv(csv_path)
        required_columns = {"timestamp", "open", "high", "low", "close", "volume"}
        if not required_columns.issubset(set(data.columns)):
            raise ValueError(f"CSV must contain columns: {required_columns}")
        data = data.sort_values("timestamp").reset_index(drop=True)
        return data

    def run(self, strategy: Any, data: pd.DataFrame, position_pct: float = 0.1) -> BacktestResult:
        balance = self.initial_balance
        peak = balance
        max_drawdown = 0.0
        position = 0.0
        entry_price = 0.0
        returns = []
        trades = 0

        for index in range(len(data)):
            price = float(data["close"].iloc[index])
            signal = strategy.generate_signal(data, index)

            if position == 0 and signal == Signal.BUY:
                allocation = balance * position_pct
                position = allocation / price
                entry_price = price
                balance -= allocation * self.fee_pct
                trades += 1
                logger.debug("Entered long at %s quantity %s", price, position)
            elif position > 0 and signal == Signal.SELL:
                pnl = position * (price - entry_price)
                balance += position * price
                balance -= balance * self.fee_pct
                returns.append(pnl)
                position = 0.0
                peak = max(peak, balance)
                drawdown = 1 - (balance / peak)
                max_drawdown = max(max_drawdown, drawdown)
                logger.debug("Exited long at %s pnl %s", price, pnl)

        if position > 0:
            pnl = position * (float(data["close"].iloc[-1]) - entry_price)
            returns.append(pnl)
            balance += position * float(data["close"].iloc[-1])
            position = 0.0

        total_pnl = balance - self.initial_balance
        win_trades = sum(1 for result in returns if result > 0)
        win_rate = (win_trades / len(returns)) * 100 if returns else 0.0
        avg_return = float(np.mean(returns)) if returns else 0.0
        total_return = (balance / self.initial_balance - 1) * 100

        return BacktestResult(
            trades=trades,
            win_rate=round(win_rate, 2),
            total_return=round(total_return, 2),
            max_drawdown=round(max_drawdown * 100, 2),
            pnl=round(total_pnl, 2),
            avg_return=round(avg_return, 2),
        )
