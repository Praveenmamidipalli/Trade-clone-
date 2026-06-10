# Trading Bot - Binance Futures Testnet

A production-grade Python trading bot for Binance Futures Testnet with clean architecture, comprehensive error handling, and structured logging.

## Features

✅ **Place Market Orders** - Execute market orders instantly  
✅ **Place Limit Orders** - Set custom price levels  
✅ **Order Status Tracking** - Check order status by ID  
✅ **Comprehensive Logging** - All API calls and errors logged to file  
✅ **Input Validation** - Robust parameter validation  
✅ **Error Handling** - Graceful handling of API and network errors  
✅ **Interactive CLI** - User-friendly command-line interface  
✅ **Clean Architecture** - Separated concerns (client, orders, validators)  

## Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py              # Package initialization
│   ├── client.py                # Binance API client wrapper
│   ├── orders.py                # Order placement logic
│   ├── validators.py            # Input validation
│   └── logging_config.py         # Logging configuration
├── cli.py                        # CLI entry point
├── requirements.txt              # Python dependencies
├── .env.example                  # Example environment variables
├── .gitignore                    # Git ignore rules
└── README.md                     # This file
```

## Prerequisites

- Python 3.7+
- pip package manager
- Binance Futures Testnet account (free)

## Setup Instructions

### 1. Create Binance Futures Testnet Account

1. Visit: https://testnet.binancefuture.com
2. Register with email
3. Verify email
4. Navigate to **Account → API Management**
5. Create new API key with the following permissions:
   - ✓ Spot Trading
   - ✓ Margin Trading
   - ✓ Futures Trading
6. Copy API Key and Secret Key

### 2. Clone/Download the Project

```bash
# Clone the repository
git clone <repository-url>
cd trading_bot

# Or extract the zip file and navigate to the directory
cd trading_bot
```

### 3. Create Python Virtual Environment (Recommended)

```bash
# Create virtual environment
python3 -m venv venv

# Activate it
# On Linux/Mac:
source venv/bin/activate

# On Windows:
venv\Scripts\activate
```

### 4. Install Dependencies

```bash
pip install -r requirements.txt
```

### 5. Configure Environment Variables

```bash
# Copy the example file
cp .env.example .env

# Edit .env and add your credentials
# BINANCE_API_KEY=your_api_key_here
# BINANCE_API_SECRET=your_api_secret_here
```

Open `.env` in your text editor and fill in:
- `BINANCE_API_KEY` - Your Binance API key from step 1
- `BINANCE_API_SECRET` - Your Binance API secret from step 1
- `BINANCE_TESTNET` - Set to `true` for testnet (default)

## Usage

### Command Reference

#### 1. Test Connection

Verify your API credentials are correct:

```bash
python cli.py check-connection
```

Output example:
```
============================================================
CONNECTION TEST
============================================================

Testing API connection...
✓ Connection successful!

Account Information:
  Total Wallet Balance: 10000.00 USDT
  Available Balance: 10000.00 USDT
```

#### 2. Place Market Order

Execute an order at current market price:

```bash
# With prompts (interactive)
python cli.py market

# Or with options
python cli.py market --symbol BTCUSDT --side BUY --quantity 0.001
python cli.py market --symbol ETHUSDT --side SELL --quantity 0.01
```

**Parameters:**
- `--symbol` - Trading pair (e.g., BTCUSDT, ETHUSDT)
- `--side` - BUY or SELL (default: BUY)
- `--quantity` - Order quantity in base asset

**Example Output:**
```
============================================================
MARKET ORDER REQUEST
============================================================
Symbol:   BTCUSDT
Side:     BUY
Quantity: 0.001
Type:     MARKET
============================================================

✓ Order Placed Successfully
  Order ID: 1234567890
  Symbol: BTCUSDT
  Side: BUY
  Type: MARKET
  Quantity: 0.001
  Status: FILLED
  Executed Qty: 0.001
  Avg Price: 45000.0
```

#### 3. Place Limit Order

Place an order at a specific price level:

```bash
# With prompts (interactive)
python cli.py limit

# Or with options
python cli.py limit --symbol BTCUSDT --side BUY --quantity 0.001 --price 44000
python cli.py limit --symbol ETHUSDT --side SELL --quantity 0.01 --price 2500
```

**Parameters:**
- `--symbol` - Trading pair
- `--side` - BUY or SELL (default: BUY)
- `--quantity` - Order quantity
- `--price` - Limit price (required)

**Example Output:**
```
============================================================
LIMIT ORDER REQUEST
============================================================
Symbol:   BTCUSDT
Side:     BUY
Quantity: 0.001
Price:    44000
Type:     LIMIT
============================================================

✓ Order Placed Successfully
  Order ID: 1234567891
  Symbol: BTCUSDT
  Side: BUY
  Type: LIMIT
  Quantity: 0.001
  Price: 44000.0
  Status: NEW
  Executed Qty: 0.0
  Avg Price: N/A
```

#### 4. Check Order Status

Query the status of a previously placed order:

```bash
# With prompts
python cli.py status

# Or with options
python cli.py status --symbol BTCUSDT --order-id 1234567890
```

**Parameters:**
- `--symbol` - Trading pair
- `--order-id` - Order ID to check

#### 5. Interactive Mode

Launch an interactive menu for placing orders:

```bash
python cli.py interactive
```

Menu options:
1. Place MARKET order
2. Place LIMIT order
3. Check order status
4. Exit

### Help Command

View available commands:

```bash
python cli.py --help
```

View specific command help:

```bash
python cli.py market --help
python cli.py limit --help
python cli.py status --help
```

## Logging

All API requests, responses, and errors are logged to the `logs/` directory.

Log files are named: `trading_bot_YYYYMMDD.log`

### Log Levels

- **INFO** - Important events (orders placed, API calls)
- **DEBUG** - Detailed information (parameters, responses)
- **WARNING** - Warning messages
- **ERROR** - Error messages and failures

### Example Log Output

```
[2024-01-15 14:30:45] INFO     [trading_bot:place_order:120] Placing MARKET order: BUY 0.001 BTCUSDT @ None
[2024-01-15 14:30:46] DEBUG    [trading_bot:_make_request:85] POST /fapi/v1/order with params: {'symbol': 'BTCUSDT', 'side': 'BUY', 'type': 'MARKET', 'quantity': 0.001, 'timestamp': 1705329045890}
[2024-01-15 14:30:46] DEBUG    [trading_bot:_make_request:95] Response: {'orderId': 1234567890, 'status': 'FILLED', ...}
[2024-01-15 14:30:46] INFO     [trading_bot:place_order:130] Order placed successfully. Order ID: 1234567890
```

## Code Architecture

### Module Overview

#### `bot/client.py`
- **BinanceClient**: Main API client wrapper
- Handles authentication, request signing, and API communication
- Supports both market and limit orders
- Implements error handling and retry logic

#### `bot/orders.py`
- **OrderPlacementService**: High-level order management
- **OrderResult**: Data class for order execution results
- Orchestrates validation, API calls, and response parsing

#### `bot/validators.py`
- **OrderValidator**: Input validation logic
- Validates symbols, sides, quantities, and prices
- Custom ValidationError exception

#### `bot/logging_config.py`
- Centralized logging configuration
- File and console handlers with rotation
- Formatted output for readability

#### `cli.py`
- Command-line interface using Click framework
- Interactive and non-interactive modes
- User-friendly prompts and output formatting

## Example Workflows

### Workflow 1: Execute a Buy Order

```bash
python cli.py market --symbol BTCUSDT --side BUY --quantity 0.001
```

### Workflow 2: Place a Sell Limit Order

```bash
python cli.py limit --symbol ETHUSDT --side SELL --quantity 0.01 --price 2800
```

### Workflow 3: Check Multiple Orders

```bash
python cli.py status --symbol BTCUSDT --order-id 1234567890
python cli.py status --symbol BTCUSDT --order-id 1234567891
```

### Workflow 4: Interactive Trading Session

```bash
python cli.py interactive
# Select options from the menu as needed
```

## Error Handling

The bot gracefully handles various error scenarios:

| Error Type | Cause | Solution |
|-----------|-------|----------|
| ValidationError | Invalid input parameters | Check parameters in help or logs |
| BinanceAPIError | API request failed | Verify credentials, network, or Binance status |
| ConnectionError | Network connectivity issue | Check internet connection |
| TimeoutError | API request took too long | Retry the request |

## Important Notes & Assumptions

### 1. Testnet Functionality
- This bot connects to **Binance Futures Testnet** by default
- Testnet balances are separate from mainnet
- No real funds are involved
- Testnet may occasionally reset; check Binance documentation

### 2. Order Quantities
- Minimum quantity typically: 0.001 BTC, 0.01 ETH
- Verify symbol specifications with `check-connection` or Binance docs
- Different trading pairs have different minimum quantities

### 3. API Rate Limits
- Binance Futures has rate limits (default: 1200 requests/minute)
- Bot implements proper timeout handling
- Consider delays if placing many orders rapidly

### 4. Price Formats
- Prices should match Binance's price precision (usually 2 decimal places for BTC/ETH)
- Quantities should match Binance's quantity precision
- Bot validates but does not adjust these automatically

### 5. Order Status
- MARKET orders execute immediately (usually FILLED status)
- LIMIT orders remain NEW until price is reached
- Use `status` command to check current state

### 6. Logs Retention
- Log files are rotated daily
- Maximum 5 backup files kept (configurable in `logging_config.py`)
- Each file max 10MB (configurable)

### 7. Security
- **Never commit `.env` file** with real credentials
- Use `.env.example` as template
- Rotate API keys periodically
- Consider using IP whitelisting on Binance

## Troubleshooting

### Issue: "BINANCE_API_KEY and BINANCE_API_SECRET must be set"

**Solution:**
1. Create `.env` file: `cp .env.example .env`
2. Add your API credentials to `.env`
3. Ensure file is in same directory as `cli.py`

### Issue: "Connection refused" or "Network error"

**Solution:**
1. Check internet connection
2. Verify testnet URL is accessible
3. Check Binance status page for outages
4. Try `python cli.py check-connection` for detailed error

### Issue: "Invalid API Key"

**Solution:**
1. Verify you copied the key correctly (no spaces)
2. Regenerate API key in Binance dashboard
3. Ensure key has correct permissions enabled

### Issue: "Minimum order quantity"

**Solution:**
1. Use minimum quantity for the symbol (usually 0.001 BTC, 0.01 ETH)
2. Check symbol specifications
3. Increase quantity in the command

## Testing

Run the connection test to verify setup:

```bash
python cli.py check-connection
```

If successful, you can proceed with placing orders. Place small test orders first:

```bash
# Test market order (minimal quantity)
python cli.py market --symbol BTCUSDT --side BUY --quantity 0.001

# Test limit order (far from current price)
python cli.py limit --symbol BTCUSDT --side BUY --quantity 0.001 --price 1000
```

## Performance & Production Considerations

- Bot is suitable for educational and small-scale trading
- For high-frequency trading, consider additional features:
  - Connection pooling
  - Rate limit handling
  - Order batch processing
  - WebSocket for real-time updates

## Development

### Adding New Features

1. **New Order Type (e.g., Stop-Limit):**
   - Extend `OrderValidator` with new type validation
   - Add parameters to `place_order()` method
   - Add CLI command in `cli.py`

2. **Database Integration:**
   - Store orders in SQLite/PostgreSQL
   - Track order history and performance

3. **Webhook Support:**
   - Receive signals from external services
   - Auto-execute orders based on conditions

## License

This project is provided as-is for educational purposes.

## Support

For issues or questions:
1. Check the logs in `logs/` directory
2. Review error messages in console output
3. Verify your Binance testnet account and credentials
4. Check Binance API documentation: https://binance-docs.github.io/

## Changelog

### Version 1.0.0
- Initial release
- Market and limit order support
- Interactive CLI interface
- Comprehensive logging
- Full error handling
- Input validation
