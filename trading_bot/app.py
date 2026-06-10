import os
import json
import time
from datetime import datetime, timedelta
from flask import Flask, render_template, request, jsonify
from dotenv import load_dotenv
from bot.client import BinanceClient
from bot.orders import OrderManager
from bot.risk import RiskManager
from bot.validators import OrderValidator, ValidationError, StrategyType
from bot.strategy import MovingAverageCrossoverStrategy, RSIStrategy, StrategyEngine, Signal
from bot.backtest import Backtester

load_dotenv()

app = Flask(__name__)

# Configure Jinja2 to not autoescape HTML files with JavaScript
app.jinja_env.autoescape = False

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


# Load session on startup
load_session()

def create_client():
    # First try session credentials
    api_key = session_data.get('api_key') or os.getenv("BINANCE_API_KEY")
    api_secret = session_data.get('api_secret') or os.getenv("BINANCE_API_SECRET")

    if not api_key or not api_secret:
        return None

    base_url = session_data.get('base_url', os.getenv("BINANCE_BASE_URL") or "https://testnet.binancefuture.com")
    return BinanceClient(api_key=api_key, api_secret=api_secret, base_url=base_url)

def create_risk_manager():
    max_risk_pct = float(os.getenv("MAX_RISK_PERCENT", "1.0"))
    daily_loss_limit_pct = float(os.getenv("DAILY_LOSS_LIMIT_PERCENT", "5.0"))
    max_leverage = int(os.getenv("MAX_LEVERAGE", "125"))
    return RiskManager(max_risk_pct=max_risk_pct, daily_loss_limit_pct=daily_loss_limit_pct, max_leverage=max_leverage)

@app.route('/')
def index():
    return render_template('dashboard.html')

@app.route('/api/account-info', methods=['GET'])
def account_info():
    try:
        client = create_client()
        if not client:
            return jsonify({
                "success": False,
                "message": "API credentials not configured",
                "account": None,
                "balance": [],
                "position": None
            })
        account = client.get_account_info()
        symbol = request.args.get('symbol', 'BTCUSDT')
        balance = client.get_balance()
        position = client.get_position(symbol)
        api_stats["calls_today"] += 1
        return jsonify({
            "success": True,
            "account": account,
            "balance": balance,
            "position": position
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e), "account": None, "balance": [], "position": None})

@app.route('/api/market-order', methods=['POST'])
def market_order():
    try:
        data = request.json
        symbol = data.get('symbol', 'BTCUSDT')
        side = data.get('side', 'BUY')
        quantity = float(data.get('quantity', 0.001))
        
        OrderValidator.validate_symbol(symbol)
        
        client = create_client()
        if not client:
            return jsonify({"error": "API credentials not set"}), 400
        
        order = OrderManager(client, create_risk_manager()).place_market_order(symbol, side, quantity)
        return jsonify({"success": True, "order": order})
    except ValidationError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        return jsonify({"error": str(e)}), 400

@app.route('/api/limit-order', methods=['POST'])
def limit_order():
    try:
        data = request.json
        symbol = data.get('symbol', 'BTCUSDT')
        side = data.get('side', 'BUY')
        quantity = float(data.get('quantity', 0.001))
        price = float(data.get('price', 0))
        
        OrderValidator.validate_symbol(symbol)
        
        client = create_client()
        if not client:
            return jsonify({"error": "API credentials not set"}), 400
        
        order = OrderManager(client, create_risk_manager()).place_limit_order(symbol, side, quantity, price)
        return jsonify({"success": True, "order": order})
    except ValidationError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        return jsonify({"error": str(e)}), 400

@app.route('/api/stop-loss', methods=['POST'])
def stop_loss():
    try:
        data = request.json
        symbol = data.get('symbol', 'BTCUSDT')
        side = data.get('side', 'BUY')
        quantity = float(data.get('quantity', 0.001))
        stop_price = float(data.get('stop_price', 0))
        
        client = create_client()
        if not client:
            return jsonify({"error": "API credentials not set"}), 400
        
        order = OrderManager(client, create_risk_manager()).place_stop_loss_order(symbol, side, quantity, stop_price)
        return jsonify({"success": True, "order": order})
    except Exception as e:
        return jsonify({"error": str(e)}), 400

@app.route('/api/take-profit', methods=['POST'])
def take_profit():
    try:
        data = request.json
        symbol = data.get('symbol', 'BTCUSDT')
        side = data.get('side', 'BUY')
        quantity = float(data.get('quantity', 0.001))
        tp_price = float(data.get('tp_price', 0))
        
        client = create_client()
        if not client:
            return jsonify({"error": "API credentials not set"}), 400
        
        order = OrderManager(client, create_risk_manager()).place_take_profit_order(symbol, side, quantity, tp_price)
        return jsonify({"success": True, "order": order})
    except Exception as e:
        return jsonify({"error": str(e)}), 400

@app.route('/api/trailing-stop', methods=['POST'])
def trailing_stop():
    try:
        data = request.json
        symbol = data.get('symbol', 'BTCUSDT')
        side = data.get('side', 'BUY')
        quantity = float(data.get('quantity', 0.001))
        activation_price = float(data.get('activation_price', 0))
        callback_rate = float(data.get('callback_rate', 0))
        
        client = create_client()
        if not client:
            return jsonify({"error": "API credentials not set"}), 400
        
        order = OrderManager(client, create_risk_manager()).place_trailing_stop_order(symbol, side, quantity, activation_price, callback_rate)
        return jsonify({"success": True, "order": order})
    except Exception as e:
        return jsonify({"error": str(e)}), 400

@app.route('/api/oco', methods=['POST'])
def oco_order():
    try:
        data = request.json
        symbol = data.get('symbol', 'BTCUSDT')
        side = data.get('side', 'BUY')
        quantity = float(data.get('quantity', 0.001))
        entry_price = float(data.get('entry_price', 0))
        stop_price = float(data.get('stop_price', 0))
        tp_price = float(data.get('tp_price', 0))
        
        client = create_client()
        if not client:
            return jsonify({"error": "API credentials not set"}), 400
        
        orders = OrderManager(client, create_risk_manager()).place_oco_order(symbol, side, quantity, stop_price, tp_price, entry_price)
        return jsonify({"success": True, "orders": orders})
    except Exception as e:
        return jsonify({"error": str(e)}), 400

@app.route('/api/order-status', methods=['GET'])
def order_status():
    try:
        symbol = request.args.get('symbol', 'BTCUSDT')
        order_id = int(request.args.get('order_id', 0))
        
        client = create_client()
        if not client:
            return jsonify({"error": "API credentials not set"}), 400
        
        status = client.get_order_status(symbol=symbol, order_id=order_id)
        return jsonify({"success": True, "status": status})
    except Exception as e:
        return jsonify({"error": str(e)}), 400

@app.route('/api/chart-data', methods=['GET'])
def chart_data():
    try:
        symbol = request.args.get('symbol', 'BTCUSDT')
        client = create_client()
        
        # Generate demo data (works with or without credentials)
        labels = [(datetime.now() - timedelta(hours=i)).strftime('%H:%M') for i in range(24, 0, -1)]
        prices = [40000 + i * 100 + (i % 5) * 200 for i in range(24)]
        
        return jsonify({
            "success": True,
            "symbol": symbol,
            "labels": labels,
            "prices": prices,
            "current_price": prices[-1]
        })
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e),
            "symbol": "BTCUSDT",
            "labels": [],
            "prices": [],
            "current_price": 0
        })

@app.route('/api/api-key-info', methods=['GET'])
def api_key_info():
    try:
        api_key = os.getenv("BINANCE_API_KEY", "")
        api_secret = os.getenv("BINANCE_API_SECRET", "")
        
        # Mask the keys for security
        masked_key = api_key[:8] + "****" + api_key[-4:] if api_key else "Not Set"
        masked_secret = "****" + api_secret[-4:] if api_secret else "Not Set"
        
        return jsonify({
            "success": True,
            "api_key_set": bool(api_key),
            "api_secret_set": bool(api_secret),
            "masked_key": masked_key,
            "masked_secret": masked_secret,
            "testnet": os.getenv("BINANCE_TESTNET", "true").lower() == "true",
            "api_calls_today": api_stats["calls_today"],
            "trades_today": api_stats["trades_today"],
            "last_api_call": api_stats["last_call"]
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 400

@app.route('/api/test-connection', methods=['POST'])
def test_connection():
    try:
        data = request.json
        api_key = data.get('api_key')
        api_secret = data.get('api_secret')
        
        if not api_key or not api_secret:
            return jsonify({"error": "API key and secret required"}), 400
        
        # Test connection
        client = BinanceClient(api_key=api_key, api_secret=api_secret, base_url=os.getenv("BINANCE_BASE_URL"))
        account = client.get_account_info()
        
        return jsonify({
            "success": True,
            "message": "✓ Connection successful",
            "account": account
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 400

@app.route('/api/trade-history', methods=['GET'])
def trade_history():
    try:
        symbol = request.args.get('symbol', 'BTCUSDT')
        limit = int(request.args.get('limit', 10))
        
        # Mock trade history (works with or without credentials)
        trades = [
            {
                "time": (datetime.now() - timedelta(hours=i)).isoformat(),
                "symbol": symbol,
                "side": "BUY" if i % 2 == 0 else "SELL",
                "quantity": 0.001 * (i + 1),
                "price": 40000 + i * 100,
                "pnl": 50 * i if i % 2 == 0 else -30 * i
            }
            for i in range(limit)
        ]
        
        return jsonify({
            "success": True,
            "trades": trades
        })
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e),
            "trades": []
        })

@app.route('/api/login', methods=['POST'])
def login():
    try:
        data = request.json
        api_key = data.get('apiKey')
        api_secret = data.get('apiSecret')
        environment = data.get('environment', '1')

        if not api_key or not api_secret:
            return jsonify({"success": False, "error": "API key and secret required"}), 400

        # Determine base URL
        environments = {
            '1': 'https://testnet.binancefuture.com',
            '2': 'https://fapi.binance.com'
        }
        base_url = environments.get(environment, environments['1'])
        env_name = 'Testnet' if environment == '1' else 'Mainnet'

        # Test connection
        client = BinanceClient(api_key=api_key, api_secret=api_secret, base_url=base_url)
        account_info = client.get_account_info()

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

        return jsonify({
            "success": True,
            "message": f"Successfully logged in to {env_name}",
            "session": session_data,
            "account": account_info
        })

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 400

@app.route('/api/logout', methods=['POST'])
def logout():
    try:
        global session_data
        session_data = {}
        save_session()

        # Remove session file
        try:
            if os.path.exists(SESSION_FILE):
                os.remove(SESSION_FILE)
        except:
            pass

        return jsonify({"success": True, "message": "Logged out successfully"})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 400

@app.route('/api/login-status', methods=['GET'])
def login_status():
    try:
        load_session()  # Ensure session is loaded
        logged_in = is_logged_in()

        if logged_in:
            return jsonify({
                "logged_in": True,
                "session": {
                    "environment": session_data.get('environment'),
                    "login_time": session_data.get('login_time')
                }
            })
        else:
            return jsonify({"logged_in": False})

    except Exception as e:
        return jsonify({"logged_in": False, "error": str(e)})

if __name__ == '__main__':
    app.run(debug=True, port=5000)
