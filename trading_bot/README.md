# Trading Bot for Binance Futures Testnet

A modular Python trading bot with advanced order types, risk management, strategy execution, real-time data, and backtesting.

## Features

- Market, limit, stop-loss, take-profit, trailing stop, and OCO-style trade execution
- Risk management with max risk per trade, position sizing, daily loss limit, and leverage validation
- Pluggable strategy engine with Moving Average Crossover and RSI strategies
- Real-time price feed with WebSocket market data caching
- Backtesting module with performance metrics
- Structured JSON logging with separate system and trade journals
- Click CLI with live bot, account info, backtest, and dashboard commands

## Installation

```bash
cd trading_bot
pip install -r requirements.txt
cp .env.example .env
# Update credentials and settings in .env
```

## Usage

```bash
python cli.py account-info
python cli.py market --symbol BTCUSDT --side BUY --quantity 0.001
python cli.py start-bot --symbol BTCUSDT --strategy ma-crossover
python cli.py backtest --symbol BTCUSDT --csv historical.csv --strategy rsi
```
