"""Trading bot package initialization."""

from .client import BinanceClient
from .orders import OrderManager
from .validators import ValidationError, OrderValidator
from .logging_config import setup_logging, get_logger
from .risk import RiskManager
from .strategy import StrategyEngine, MovingAverageCrossoverStrategy, RSIStrategy
from .ws import MarketDataFeed
from .backtest import Backtester, BacktestResult

__all__ = [
    "BinanceClient",
    "OrderManager",
    "ValidationError",
    "OrderValidator",
    "setup_logging",
    "get_logger",
    "RiskManager",
    "StrategyEngine",
    "MovingAverageCrossoverStrategy",
    "RSIStrategy",
    "MarketDataFeed",
    "Backtester",
    "BacktestResult",
]
