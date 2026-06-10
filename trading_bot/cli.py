import os
import time
import json
import getpass
from typing import Callable, Dict, Optional, Any

import click
from dotenv import load_dotenv

from bot.backtest import Backtester
from bot.client import BinanceClient
from bot.logging_config import setup_logging
from bot.orders import OrderManager
from bot.risk import RiskManager
from bot.strategy import (
    MovingAverageCrossoverStrategy,
    RSIStrategy,
    Signal,
    Strategy,
    StrategyEngine,
)
from bot.validators import OrderValidator, StrategyType, ValidationError
from bot.ws import MarketDataFeed

# Session management for login
SESSION_FILE = ".trading_session"
session_data = {}


def load_session():
    """Load session data from file"""
    global session_data
    try:
        if os.path.exists(SESSION_FILE):
            with open(SESSION_FILE, 'r') as f:
                session_data = json.load(f)
    except:
        session_data = {}


def save_session():
    """Save session data to file"""
    try:
        with open(SESSION_FILE, 'w') as f:
            json.dump(session_data, f)
    except:
        pass


def is_logged_in():
    """Check if user is logged in"""
    return session_data.get('logged_in', False) and session_data.get('api_key') and session_data.get('api_secret')


def login_required(f):
    """Decorator to require login for commands - simplified version"""
    def wrapper(*args, **kwargs):
        load_session()  # Ensure session is loaded
        if not is_logged_in():
            raise click.ClickException("You must login first. Use 'python cli.py login' to authenticate.")
        return f(*args, **kwargs)
    return wrapper


def create_client() -> BinanceClient:
    load_dotenv()

    # First try session credentials
    api_key = session_data.get('api_key') or os.getenv("BINANCE_API_KEY")
    api_secret = session_data.get('api_secret') or os.getenv("BINANCE_API_SECRET")

    if not api_key or not api_secret:
        raise click.ClickException("BINANCE_API_KEY and BINANCE_API_SECRET must be set. Use 'python cli.py login' to authenticate.")

    return BinanceClient(
        api_key=api_key,
        api_secret=api_secret,
        base_url=os.getenv("BINANCE_BASE_URL") or session_data.get('base_url', "https://testnet.binancefuture.com"),
    )


def create_risk_manager() -> RiskManager:
    return RiskManager(
        max_risk_pct=float(os.getenv("MAX_RISK_PERCENT", "1.0")),
        daily_loss_limit_pct=float(os.getenv("DAILY_LOSS_LIMIT_PERCENT", "5.0")),
        max_leverage=int(os.getenv("MAX_LEVERAGE", "125")),
    )


def strategy_factory(strategy_name: str) -> Strategy:
    if strategy_name == StrategyType.MA_CROSSOVER.value:
        return MovingAverageCrossoverStrategy()
    elif strategy_name == StrategyType.RSI.value:
        return RSIStrategy()
    else:
        raise click.ClickException(f"Unsupported strategy: {strategy_name}")


def print_order_response(order: Dict[str, Any]) -> None:
    click.echo("\n=== ORDER RESPONSE ===")
    for key in ["orderId", "symbol", "side", "type", "status", "executedQty", "avgPrice"]:
        if key in order:
            click.echo(f"{key}: {order[key]}")
    click.echo("=======================\n")


@click.group()
@click.option("--log-dir", default="logs")
def cli(log_dir: str) -> None:
    setup_logging(log_dir)
    load_session()


@cli.command()
def login():
    """Login with Binance API credentials"""
    click.echo("🔐 Binance Futures Testnet Login")
    click.echo("=" * 40)

    # Check if already logged in
    if is_logged_in():
        if not click.confirm("You are already logged in. Do you want to login with different credentials?"):
            return

    # Get credentials
    api_key = click.prompt("Enter your Binance API Key", hide_input=True)
    api_secret = click.prompt("Enter your Binance API Secret", hide_input=True)

    # Optional: Choose environment
    environments = {
        '1': ('Testnet', 'https://testnet.binancefuture.com'),
        '2': ('Mainnet', 'https://fapi.binance.com')
    }

    click.echo("\nSelect environment:")
    for key, (name, url) in environments.items():
        click.echo(f"{key}. {name} ({url})")

    env_choice = click.prompt("Enter choice", default='1', show_default=True)

    if env_choice not in environments:
        raise click.ClickException("Invalid environment choice")

    env_name, base_url = environments[env_choice]

    # Test connection
    click.echo(f"\n🔍 Testing connection to {env_name}...")
    try:
        test_client = BinanceClient(api_key=api_key, api_secret=api_secret, base_url=base_url)
        account_info = test_client.get_account_info()
        click.echo("✅ Connection successful!")
        click.echo(f"Account Type: {account_info.get('accountType', 'Unknown')}")

    except Exception as e:
        raise click.ClickException(f"❌ Connection failed: {str(e)}")

    # Save session
    global session_data
    session_data = {
        'logged_in': True,
        'api_key': api_key,
        'api_secret': api_secret,
        'base_url': base_url,
        'environment': env_name,
        'login_time': time.time()
    }
    save_session()

    click.echo(f"✅ Successfully logged in to {env_name}!")
    click.echo("You can now use trading commands.")


@cli.command()
def logout():
    """Logout and clear session"""
    if not is_logged_in():
        click.echo("You are not logged in.")
        return

    # Clear session
    global session_data
    session_data = {}
    save_session()

    # Remove session file
    try:
        if os.path.exists(SESSION_FILE):
            os.remove(SESSION_FILE)
    except:
        pass

    click.echo("✅ Successfully logged out.")


@cli.command(name="login-status")
def login_status():
    """Show login and account status"""
    load_session()
    if is_logged_in():
        click.echo("🔐 Login Status: LOGGED IN")
        click.echo(f"Environment: {session_data.get('environment', 'Unknown')}")
        click.echo(f"Login Time: {time.ctime(session_data.get('login_time', 0))}")

        try:
            client = create_client()
            account_info = client.get_account_info()
            balance = client.get_balance()

            click.echo("\n💰 Account Information:")
            click.echo(f"Account Type: {account_info.get('accountType', 'Unknown')}")
            click.echo(f"Total Balance: {len(balance)} assets")

            # Show USDT balance
            usdt_balance = next((b for b in balance if b['asset'] == 'USDT'), None)
            if usdt_balance:
                click.echo(f"USDT Balance: {float(usdt_balance.get('balance', 0)):.2f}")
                click.echo(f"Available: {float(usdt_balance.get('availableBalance', 0)):.2f}")

        except Exception as e:
            click.echo(f"⚠️  Could not fetch account info: {str(e)}")

    else:
        click.echo("🔐 Login Status: NOT LOGGED IN")
        click.echo("Use 'python cli.py login' to authenticate.")


@cli.command()
@click.option("--symbol", default=lambda: os.getenv("DEFAULT_SYMBOL", "BTCUSDT"))
def account_info(symbol: str) -> None:
    load_session()
    if not is_logged_in():
        raise click.ClickException("You must login first. Use 'python cli.py login' to authenticate.")

    client = create_client()
    balance = client.get_balance()
    position = client.get_position(symbol)

    click.echo("Account Info:")
    click.echo(f"Assets: {len(balance)}")
    click.echo(f"Symbol: {symbol}")
    click.echo(f"Position: {position}")


@cli.command()
@click.option("--symbol", default=lambda: os.getenv("DEFAULT_SYMBOL", "BTCUSDT"))
@click.option("--side", required=True, type=click.Choice(["BUY", "SELL"]))
@click.option("--quantity", required=True, type=float)
def market(symbol: str, side: str, quantity: float) -> None:
    load_session()
    if not is_logged_in():
        raise click.ClickException("You must login first. Use 'python cli.py login' to authenticate.")

    try:
        OrderValidator.validate_symbol(symbol)
        order = OrderManager(create_client(), create_risk_manager()).place_market_order(
            symbol, side, quantity
        )
        print_order_response(order)
    except ValidationError as e:
        raise click.ClickException(str(e))


@cli.command()
@click.option("--symbol", default=lambda: os.getenv("DEFAULT_SYMBOL", "BTCUSDT"))
@click.option("--side", required=True, type=click.Choice(["BUY", "SELL"]))
@click.option("--quantity", required=True, type=float)
@click.option("--price", required=True, type=float)
def limit(symbol: str, side: str, quantity: float, price: float) -> None:
    load_session()
    if not is_logged_in():
        raise click.ClickException("You must login first. Use 'python cli.py login' to authenticate.")

    try:
        order = OrderManager(create_client(), create_risk_manager()).place_limit_order(
            symbol, side, quantity, price
        )
        print_order_response(order)
    except ValidationError as e:
        raise click.ClickException(str(e))


@cli.command(name="stop-loss")
@click.option("--symbol", default=lambda: os.getenv("DEFAULT_SYMBOL", "BTCUSDT"))
@click.option("--side", required=True, type=click.Choice(["BUY", "SELL"]))
@click.option("--quantity", required=True, type=float)
@click.option("--stop-price", required=True, type=float)
def stop_loss(symbol: str, side: str, quantity: float, stop_price: float) -> None:
    load_session()
    if not is_logged_in():
        raise click.ClickException("You must login first. Use 'python cli.py login' to authenticate.")

    order = OrderManager(create_client(), create_risk_manager()).place_stop_loss_order(
        symbol, side, quantity, stop_price
    )
    print_order_response(order)


@cli.command(name="take-profit")
@click.option("--symbol", default=lambda: os.getenv("DEFAULT_SYMBOL", "BTCUSDT"))
@click.option("--side", required=True, type=click.Choice(["BUY", "SELL"]))
@click.option("--quantity", required=True, type=float)
@click.option("--take-profit-price", required=True, type=float)
def take_profit(symbol: str, side: str, quantity: float, take_profit_price: float) -> None:
    load_session()
    if not is_logged_in():
        raise click.ClickException("You must login first. Use 'python cli.py login' to authenticate.")

    order = OrderManager(create_client(), create_risk_manager()).place_take_profit_order(
        symbol, side, quantity, take_profit_price
    )
    print_order_response(order)


@cli.command(name="trailing-stop")
@click.option("--symbol", default=lambda: os.getenv("DEFAULT_SYMBOL", "BTCUSDT"))
@click.option("--side", required=True, type=click.Choice(["BUY", "SELL"]))
@click.option("--quantity", required=True, type=float)
@click.option("--activation-price", required=True, type=float)
@click.option("--callback-rate", required=True, type=float)
def trailing_stop(symbol: str, side: str, quantity: float, activation_price: float, callback_rate: float) -> None:
    load_session()
    if not is_logged_in():
        raise click.ClickException("You must login first. Use 'python cli.py login' to authenticate.")

    order = OrderManager(create_client(), create_risk_manager()).place_trailing_stop_order(
        symbol, side, quantity, activation_price, callback_rate
    )
    print_order_response(order)


@cli.command()
@click.option("--symbol", default=lambda: os.getenv("DEFAULT_SYMBOL", "BTCUSDT"))
@click.option("--side", required=True, type=click.Choice(["BUY", "SELL"]))
@click.option("--quantity", required=True, type=float)
@click.option("--entry-price", required=True, type=float)
@click.option("--stop-price", required=True, type=float)
@click.option("--take-profit-price", required=True, type=float)
def oco(symbol: str, side: str, quantity: float, entry_price: float, stop_price: float, take_profit_price: float) -> None:
    load_session()
    if not is_logged_in():
        raise click.ClickException("You must login first. Use 'python cli.py login' to authenticate.")

    orders = OrderManager(create_client(), create_risk_manager()).place_oco_order(
        symbol, side, quantity, stop_price, take_profit_price, entry_price
    )
    print_order_response(orders["stop_order"])
    print_order_response(orders["take_profit_order"])


@cli.command()
@click.option("--symbol", default=lambda: os.getenv("DEFAULT_SYMBOL", "BTCUSDT"))
@click.option("--order-id", required=True, type=int)
def status(symbol: str, order_id: int) -> None:
    load_session()
    if not is_logged_in():
        raise click.ClickException("You must login first. Use 'python cli.py login' to authenticate.")

    order = create_client().get_order_status(symbol, order_id)
    print_order_response(order)


@cli.command()
@click.option("--symbol", default=lambda: os.getenv("DEFAULT_SYMBOL", "BTCUSDT"))
@click.option("--strategy", default=StrategyType.MA_CROSSOVER.value,
              type=click.Choice([StrategyType.MA_CROSSOVER.value, StrategyType.RSI.value]))
@click.option("--quantity", default=lambda: float(os.getenv("DEFAULT_QUANTITY", "0.001")))
@click.option("--leverage", default=lambda: int(os.getenv("DEFAULT_LEVERAGE", "10")))
def start_bot(symbol: str, strategy: str, quantity: float, leverage: int) -> None:
    load_session()
    if not is_logged_in():
        raise click.ClickException("You must login first. Use 'python cli.py login' to authenticate.")
    client = create_client()
    risk_manager = create_risk_manager()
    order_manager = OrderManager(client, risk_manager)
    strategy_obj = strategy_factory(strategy)
    feed = MarketDataFeed()

    def order_callback(symbol_name: str, signal: Signal, price: float, df: Dict[str, Any]) -> None:
        try:
            balance_data = client.get_balance()
            usdt_balance = next((float(b["balance"]) for b in balance_data if b["asset"] == "USDT"), 0.0)

            if not risk_manager.is_within_daily_loss_limit(usdt_balance):
                click.echo("Daily loss limit reached")
                feed.stop()
                return

            side = "BUY" if signal == Signal.BUY else "SELL"
            order = order_manager.place_market_order(symbol_name, side, quantity)
            print_order_response(order)

        except Exception as e:
            click.echo(f"Error: {e}")

    engine = StrategyEngine(strategy_obj, symbol, order_callback)

    feed.subscribe(
        symbol,
        lambda sym, price, candle: engine.update_price(
            price, candle.get("timestamp", int(time.time() * 1000))
        )
    )

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        feed.stop()


@cli.command()
@click.option("--csv", required=True, type=click.Path(exists=True))
@click.option("--strategy", default=StrategyType.MA_CROSSOVER.value,
              type=click.Choice([StrategyType.MA_CROSSOVER.value, StrategyType.RSI.value]))
@click.option("--balance", default=10000.0)
def backtest(csv: str, strategy: str, balance: float) -> None:
    data = Backtester.load_data(csv)
    engine = strategy_factory(strategy)
    result = Backtester(balance).run(engine, data)

    click.echo(f"Trades: {result.trades}")
    click.echo(f"Win rate: {result.win_rate}%")
    click.echo(f"Return: {result.total_return}%")
    click.echo(f"Drawdown: {result.max_drawdown}%")
    click.echo(f"PnL: {result.pnl}")


if __name__ == "__main__":
    cli()