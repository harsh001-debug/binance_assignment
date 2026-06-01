# Binance Futures Testnet Trading Bot

A small Python CLI application for placing orders on the Binance USDT-M Futures Testnet.

This project was built for the Python Developer Intern assignment. It supports market, limit, and bonus stop-limit orders, validates CLI/UI input, separates the API/client layer from the command layer, and logs requests, responses, and errors to a file.

## Features

- Place `MARKET` and `LIMIT` orders on Binance Futures Testnet
- Bonus: place `STOP_LIMIT` orders
- Bonus: simple local web UI
- Supports `BUY` and `SELL`
- CLI validation for symbol, side, order type, quantity, price, and stop price
- Separate client, order service, validation, and CLI modules
- Logs API requests, responses, and errors to `logs/trading_bot.log`
- Redacts sensitive fields such as API keys and signatures
- Clear success/failure output with `orderId`, `status`, `executedQty`, and `avgPrice`

## Project Structure

```text
trading_bot/
  bot/
    __init__.py
    client.py
    logging_config.py
    orders.py
    validators.py
  cli.py
  ui.py              # local web UI
README.md
requirements.txt
.env.example
```

## Setup

1. Create and activate a Binance Futures Testnet account:

   <https://testnet.binancefuture.com>

2. Generate API credentials from the Futures Testnet dashboard.

3. Create a virtual environment:

   ```bash
   python -m venv .venv
   .venv\Scripts\activate
   ```

4. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

5. Set your credentials as environment variables:

   PowerShell:

   ```powershell
   $env:BINANCE_API_KEY="your_testnet_api_key"
   $env:BINANCE_API_SECRET="your_testnet_api_secret"
   ```

   Command Prompt:

   ```bat
   set BINANCE_API_KEY=your_testnet_api_key
   set BINANCE_API_SECRET=your_testnet_api_secret
   ```

   You can also create a local `.env` file using `.env.example` as a template. Do not commit `.env`.

## Run Examples

Market order:

```bash
python -m trading_bot.cli --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
```

Limit order:

```bash
python -m trading_bot.cli --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 120000
```

Bonus stop-limit order:

```bash
python -m trading_bot.cli --symbol BTCUSDT --side BUY --type STOP_LIMIT --quantity 0.001 --price 119500 --stop-price 119000
```

Use a custom log file:

```bash
python -m trading_bot.cli --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001 --log-file logs/market_order.log
```

## Run The Web UI

Start the local UI:

```bash
python -m trading_bot.ui
```

Open:

```text
http://127.0.0.1:8000
```

The UI uses the same validation, API client, order service, and logging flow as the CLI. UI logs are written to `logs/trading_bot_ui.log` by default.

## CLI Options

| Option | Required | Example | Notes |
| --- | --- | --- | --- |
| `--symbol` | Yes | `BTCUSDT` | Uppercase symbol ending in `USDT` |
| `--side` | Yes | `BUY` | `BUY` or `SELL` |
| `--type` | Yes | `MARKET` | `MARKET`, `LIMIT`, or `STOP_LIMIT` |
| `--quantity` | Yes | `0.001` | Must be greater than zero |
| `--price` | For `LIMIT` and `STOP_LIMIT` | `120000` | Must be greater than zero |
| `--stop-price` | For `STOP_LIMIT` | `119000` | Must be greater than zero |
| `--base-url` | No | `https://testnet.binancefuture.com` | Defaults to Binance Futures Testnet |
| `--recv-window` | No | `5000` | Binance request receive window |
| `--log-file` | No | `logs/trading_bot.log` | File where API logs are written |

## Expected Output

```text
Order Request Summary
Symbol: BTCUSDT
Side: BUY
Type: MARKET
Quantity: 0.001

Order placed successfully.
Order Response Details
Order ID: 123456789
Status: NEW
Executed Qty: 0.001
Average Price: 0
```

## Logging

Logs are written to `logs/trading_bot.log` by default. Each run records:

- Request method and endpoint
- Sanitized request parameters
- HTTP status code
- API response body
- Network/API validation errors

Sensitive values such as API keys, secrets, and signatures are never logged.

To satisfy the assignment deliverable for log files, run at least one market order and one limit order with your testnet credentials:

```bash
python -m trading_bot.cli --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001 --log-file logs/market_order.log
python -m trading_bot.cli --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 120000 --log-file logs/limit_order.log
```

Submit `logs/market_order.log` and `logs/limit_order.log` with the repository or zip folder.

## Run Tests

The tests use only Python's standard library and do not call Binance:

```bash
python -m unittest discover -s tests
```

## Assumptions

- This bot targets Binance USDT-M Futures Testnet only.
- API credentials are provided through environment variables.
- The CLI performs local validation, while exchange-specific rules such as minimum notional, tick size, and step size are finally enforced by Binance.
- For limit and stop-limit orders, `timeInForce` is set to `GTC`.

## Safety Notes

- Use Futures Testnet credentials only.
- Do not commit real API keys or secrets.
- If Binance returns a precision, margin, leverage, or insufficient-balance error, adjust quantity/price or fund the testnet wallet.
