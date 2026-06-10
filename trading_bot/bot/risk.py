import json
import logging
import os
from dataclasses import dataclass
from datetime import date
from typing import Dict, Optional

logger = logging.getLogger("trading_bot.system")


@dataclass
class DailyLossState:
    date: str
    realized_loss: float


class RiskManager:
    """Risk management utilities for position sizing and limits."""

    def __init__(self, max_risk_pct: float = 1.0, daily_loss_limit_pct: float = 5.0, max_leverage: int = 125, persist_path: str = "risk_state.json") -> None:
        self.max_risk_pct = max_risk_pct
        self.daily_loss_limit_pct = daily_loss_limit_pct
        self.max_leverage = max_leverage
        self.persist_path = persist_path
        self.state = self._load_state()

    def _load_state(self) -> DailyLossState:
        if os.path.exists(self.persist_path):
            with open(self.persist_path, "r", encoding="utf-8") as handler:
                payload = json.load(handler)
                return DailyLossState(**payload)
        return DailyLossState(date=str(date.today()), realized_loss=0.0)

    def _save_state(self) -> None:
        with open(self.persist_path, "w", encoding="utf-8") as handler:
            json.dump(self.state.__dict__, handler)

    def reset_daily_loss(self) -> None:
        today = str(date.today())
        if self.state.date != today:
            self.state.date = today
            self.state.realized_loss = 0.0
            self._save_state()

    def record_trade_pnl(self, pnl: float) -> None:
        self.reset_daily_loss()
        if pnl < 0:
            self.state.realized_loss += abs(pnl)
            self._save_state()
            logger.info("Recorded trade loss: %s, daily loss total %s", pnl, self.state.realized_loss)

    def is_within_daily_loss_limit(self, account_balance: float) -> bool:
        self.reset_daily_loss()
        allowed_loss = account_balance * (self.daily_loss_limit_pct / 100.0)
        return self.state.realized_loss < allowed_loss

    def validate_leverage(self, leverage: int) -> int:
        if leverage < 1 or leverage > self.max_leverage:
            raise ValueError(f"Leverage must be between 1 and {self.max_leverage}")
        return leverage

    def calculate_position_size(self, account_balance: float, entry_price: float, stop_loss_price: float, side: str) -> float:
        if stop_loss_price <= 0 or entry_price <= 0:
            raise ValueError("Entry and stop-loss prices must be positive")
        risk_amount = account_balance * (self.max_risk_pct / 100.0)
        stop_distance = abs(entry_price - stop_loss_price)
        if stop_distance == 0:
            raise ValueError("Stop loss must differ from entry price")
        quantity = risk_amount / stop_distance
        logger.debug("Position sizing: balance=%s, risk_amount=%s, stop_distance=%s, quantity=%s", account_balance, risk_amount, stop_distance, quantity)
        return round(quantity, 8)
