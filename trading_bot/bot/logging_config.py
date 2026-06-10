import json
import logging
import os
from logging.handlers import TimedRotatingFileHandler
from typing import Any, Dict


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload: Dict[str, Any] = {
            "timestamp": self.formatTime(record, self.datefmt),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
        }
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload, default=str)


def _ensure_dir(path: str) -> None:
    os.makedirs(path, exist_ok=True)


def setup_logging(log_dir: str = "logs") -> None:
    _ensure_dir(log_dir)

    system_logger = logging.getLogger("trading_bot.system")
    trade_logger = logging.getLogger("trading_bot.trade")

    system_logger.setLevel(logging.DEBUG)
    trade_logger.setLevel(logging.INFO)

    formatter = JsonFormatter(datefmt="%Y-%m-%dT%H:%M:%S")

    system_file = TimedRotatingFileHandler(os.path.join(log_dir, "system.log"), when="midnight", backupCount=14, encoding="utf-8")
    system_file.setFormatter(formatter)
    system_file.setLevel(logging.DEBUG)

    trade_file = TimedRotatingFileHandler(os.path.join(log_dir, "trade_journal.log"), when="midnight", backupCount=28, encoding="utf-8")
    trade_file.setFormatter(formatter)
    trade_file.setLevel(logging.INFO)

    console = logging.StreamHandler()
    console.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s", datefmt="%Y-%m-%d %H:%M:%S"))
    console.setLevel(logging.INFO)

    for logger_obj in [system_logger, trade_logger]:
        logger_obj.handlers.clear()
        logger_obj.addHandler(system_file if logger_obj.name.endswith("system") else trade_file)
        logger_obj.addHandler(console)
        logger_obj.propagate = False


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(name)
