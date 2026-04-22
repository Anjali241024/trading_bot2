# Binance Futures Testnet Trading Bot

A simple Python CLI project for placing or simulating Binance Futures Testnet orders.  
It supports `MARKET`, `LIMIT`, and `STOP_LIMIT` orders, validates user input, logs activity, and can run even without API keys by switching to local simulation mode.

## Project Structure

```text
trading_bot/
|-- bot/
|   |-- __init__.py
|   |-- client.py
|   |-- logging_config.py
|   |-- orders.py
|   `-- validators.py
|-- logs/
|   `-- trading_bot.log
|-- cli.py
|-- README.md
`-- requirements.txt
```

## Features

- Interactive CLI input when you run `python cli.py` without arguments
- Flag-based CLI input for faster repeated usage
- Local simulation mode when API credentials are not provided
- Real Binance Futures Testnet order placement when credentials are available
- Validation for symbol, side, order type, quantity, price, and stop price
- Console and file logging with rotating log files

## Requirements

- Python 3.8+
- `requests>=2.31.0`

Install dependencies:

```bash
pip install -r requirements.txt
```

## How It Works

The bot has two modes:

1. Simulation mode
   If you do not provide `--api-key` and `--api-secret`, the CLI validates the order and prints a simulated response locally.

2. Live testnet mode
   If you provide valid Binance Futures Testnet credentials, the bot sends the order to Binance Testnet.

## Running the Project

### 1. Interactive mode

Run:

```bash
python cli.py
```

You will be prompted for:

- Symbol
- Side
- Order type
- Quantity
- Price if required
- Stop price if required

### 2. Simulation mode with arguments

Example:

```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
```

Because no API credentials are provided, this runs in local simulation mode.

### 3. Live Binance Testnet mode

Pass credentials inline:

```bash
python cli.py --api-key YOUR_KEY --api-secret YOUR_SECRET --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
```

Or set environment variables first.

Windows PowerShell:

```powershell
$env:BINANCE_API_KEY="your_api_key"
$env:BINANCE_API_SECRET="your_api_secret"
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
```

Linux/macOS:

```bash
export BINANCE_API_KEY="your_api_key"
export BINANCE_API_SECRET="your_api_secret"
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
```

## Order Examples

### Market Order

```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
```

### Limit Order

```bash
python cli.py --symbol ETHUSDT --side SELL --type LIMIT --quantity 0.01 --price 3000
```

### Stop-Limit Order

```bash
python cli.py --symbol BTCUSDT --side BUY --type STOP_LIMIT --quantity 0.001 --price 65000 --stop-price 64800
```

## Example Output

### Simulation mode

```text
+----------------------------------------------+
|   Binance Futures Testnet - Trading Bot      |
+----------------------------------------------+

--------------------------------------------------
  ORDER REQUEST SUMMARY
--------------------------------------------------
  Symbol    : BTCUSDT
  Side      : BUY
  Type      : MARKET
  Quantity  : 0.001
--------------------------------------------------

[INFO] No API key/secret found. Simulating order locally.

--------------------------------------------------
  ORDER RESPONSE
--------------------------------------------------
  Order ID    : SIMULATED-ORDER
  Client OID  : local-preview
  Symbol      : BTCUSDT
  Side        : BUY
  Type        : MARKET
  Status      : FILLED
  Orig Qty    : 0.001
  Executed Qty: 0.001
  Avg Price   : N/A
  Price       : MARKET
  Time        : local-run
--------------------------------------------------
[SUCCESS] Simulated order created! ID = SIMULATED-ORDER  Status = FILLED
```

## Logging

The bot writes logs to:

```text
logs/trading_bot.log
```

Logging behavior:

- Console logs show `INFO` and above
- File logs include `DEBUG` details
- Rotating file handler prevents unlimited log growth

## Validation Rules

- `symbol` must be alphanumeric
- `side` must be `BUY` or `SELL`
- `type` must be `MARKET`, `LIMIT`, or `STOP_LIMIT`
- `quantity` must be greater than zero
- `price` is required for `LIMIT` and `STOP_LIMIT`
- `stop_price` is required for `STOP_LIMIT`

## Common Errors

### Missing required values

If you run `python cli.py` with no flags, the CLI now asks for values interactively instead of failing.

### Insufficient margin

If you use real Binance Testnet credentials and see:

```text
Binance API error -2019: Margin is insufficient.
```

that means the bot is working, but Binance rejected the order because the testnet account does not have enough available margin.

## Notes

- This project uses Binance Futures Testnet, not mainnet
- API calls are made using plain `requests`
- HMAC-SHA256 signing is handled in `bot/client.py`
- Exchange-specific precision filters are mostly left for Binance to validate

## Future Improvements

- Add account balance check before placing live orders
- Add dry-run flag separate from missing-credentials simulation
- Add unit tests for validators and CLI flows
- Improve order summary formatting inside shared formatter functions
