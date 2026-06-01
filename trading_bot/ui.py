from __future__ import annotations

import argparse
import json
import logging
from decimal import Decimal
from html import escape
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

from trading_bot.bot.client import BinanceAPIError, BinanceFuturesClient, NetworkError
from trading_bot.bot.logging_config import setup_logging
from trading_bot.bot.orders import OrderService
from trading_bot.bot.settings import get_credentials, load_env_file
from trading_bot.bot.validators import ValidationError, validate_order_input


DEFAULT_BASE_URL = "https://testnet.binancefuture.com"
DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8000


HTML_PAGE = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Binance Futures Testnet Bot</title>
  <style>
    :root {
      color-scheme: light;
      --bg: #f6f8fb;
      --panel: #ffffff;
      --text: #172033;
      --muted: #647086;
      --border: #d9e1ec;
      --accent: #0f62fe;
      --accent-dark: #0043ce;
      --danger: #b42318;
      --success: #087443;
      --shadow: 0 12px 32px rgba(23, 32, 51, 0.08);
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: Arial, Helvetica, sans-serif;
      background: var(--bg);
      color: var(--text);
    }
    header {
      background: var(--panel);
      border-bottom: 1px solid var(--border);
      padding: 18px 24px;
    }
    header h1 {
      margin: 0;
      font-size: 22px;
      letter-spacing: 0;
    }
    header p {
      margin: 6px 0 0;
      color: var(--muted);
      font-size: 14px;
    }
    main {
      width: min(1100px, calc(100% - 32px));
      margin: 24px auto;
      display: grid;
      grid-template-columns: minmax(320px, 430px) 1fr;
      gap: 20px;
      align-items: start;
    }
    section {
      background: var(--panel);
      border: 1px solid var(--border);
      border-radius: 8px;
      box-shadow: var(--shadow);
    }
    .form-panel { padding: 20px; }
    .status {
      display: flex;
      justify-content: space-between;
      gap: 12px;
      padding: 12px 14px;
      margin-bottom: 18px;
      border-radius: 8px;
      background: #eef4ff;
      color: #173b75;
      font-size: 14px;
    }
    form {
      display: grid;
      gap: 14px;
    }
    label {
      display: grid;
      gap: 7px;
      font-size: 14px;
      font-weight: 700;
    }
    input, select {
      width: 100%;
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 11px 12px;
      font: inherit;
      color: var(--text);
      background: #fff;
    }
    input:focus, select:focus {
      outline: 3px solid rgba(15, 98, 254, 0.18);
      border-color: var(--accent);
    }
    .row {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 12px;
    }
    .hint {
      color: var(--muted);
      font-size: 12px;
      font-weight: 400;
    }
    button {
      border: 0;
      border-radius: 8px;
      padding: 12px 14px;
      background: var(--accent);
      color: #fff;
      font-weight: 700;
      cursor: pointer;
      font-size: 15px;
    }
    button:hover { background: var(--accent-dark); }
    button:disabled {
      background: #9aa8bd;
      cursor: not-allowed;
    }
    .result-panel {
      min-height: 520px;
      overflow: hidden;
    }
    .result-header {
      padding: 16px 18px;
      border-bottom: 1px solid var(--border);
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
    }
    .result-header h2 {
      margin: 0;
      font-size: 18px;
    }
    .pill {
      border-radius: 999px;
      padding: 5px 10px;
      background: #eef2f6;
      color: var(--muted);
      font-size: 12px;
      font-weight: 700;
    }
    .content {
      padding: 18px;
      display: grid;
      gap: 16px;
    }
    .message {
      border-radius: 8px;
      padding: 12px 14px;
      background: #f7f9fc;
      color: var(--muted);
      border: 1px solid var(--border);
    }
    .message.success {
      background: #edfff6;
      color: var(--success);
      border-color: #a6e8c8;
    }
    .message.error {
      background: #fff1f0;
      color: var(--danger);
      border-color: #ffcdc7;
    }
    dl {
      display: grid;
      grid-template-columns: 150px 1fr;
      gap: 10px 14px;
      margin: 0;
    }
    dt {
      color: var(--muted);
      font-weight: 700;
    }
    dd {
      margin: 0;
      overflow-wrap: anywhere;
    }
    pre {
      margin: 0;
      border-radius: 8px;
      border: 1px solid var(--border);
      background: #101828;
      color: #e6edf7;
      padding: 14px;
      overflow: auto;
      max-height: 260px;
      font-size: 13px;
    }
    @media (max-width: 820px) {
      main { grid-template-columns: 1fr; }
      .row { grid-template-columns: 1fr; }
      dl { grid-template-columns: 1fr; }
    }
  </style>
</head>
<body>
  <header>
    <h1>Binance Futures Testnet Trading Bot</h1>
    <p>Place MARKET, LIMIT, and STOP_LIMIT orders on the USDT-M testnet.</p>
  </header>
  <main>
    <section class="form-panel">
      <div class="status">
        <span>API credentials</span>
        <strong id="credentialStatus">Checking...</strong>
      </div>
      <form id="orderForm">
        <label>
          Symbol
          <input name="symbol" value="BTCUSDT" autocomplete="off" required>
          <span class="hint">USDT-M symbol, for example BTCUSDT or ETHUSDT.</span>
        </label>
        <div class="row">
          <label>
            Side
            <select name="side" required>
              <option>BUY</option>
              <option>SELL</option>
            </select>
          </label>
          <label>
            Order Type
            <select name="order_type" id="orderType" required>
              <option>MARKET</option>
              <option>LIMIT</option>
              <option>STOP_LIMIT</option>
            </select>
          </label>
        </div>
        <label>
          Quantity
          <input name="quantity" value="0.001" inputmode="decimal" required>
        </label>
        <label id="priceGroup">
          Price
          <input name="price" id="priceInput" value="120000" inputmode="decimal">
          <span class="hint">Required for LIMIT and STOP_LIMIT orders.</span>
        </label>
        <label id="stopPriceGroup">
          Stop Price
          <input name="stop_price" id="stopPriceInput" value="119000" inputmode="decimal">
          <span class="hint">Required only for STOP_LIMIT orders.</span>
        </label>
        <button id="submitButton" type="submit">Place Testnet Order</button>
      </form>
    </section>
    <section class="result-panel">
      <div class="result-header">
        <h2>Order Result</h2>
        <span class="pill">Testnet only</span>
      </div>
      <div class="content">
        <div id="message" class="message">Submit an order to see the request summary and exchange response.</div>
        <dl id="summary"></dl>
        <pre id="rawResponse">{}</pre>
      </div>
    </section>
  </main>
  <script>
    const form = document.getElementById("orderForm");
    const orderType = document.getElementById("orderType");
    const priceGroup = document.getElementById("priceGroup");
    const stopPriceGroup = document.getElementById("stopPriceGroup");
    const priceInput = document.getElementById("priceInput");
    const stopPriceInput = document.getElementById("stopPriceInput");
    const button = document.getElementById("submitButton");
    const message = document.getElementById("message");
    const summary = document.getElementById("summary");
    const rawResponse = document.getElementById("rawResponse");
    const credentialStatus = document.getElementById("credentialStatus");

    function updateFields() {
      const type = orderType.value;
      const needsPrice = type === "LIMIT" || type === "STOP_LIMIT";
      const needsStopPrice = type === "STOP_LIMIT";
      priceGroup.style.display = needsPrice ? "grid" : "none";
      stopPriceGroup.style.display = needsStopPrice ? "grid" : "none";
      priceInput.required = needsPrice;
      stopPriceInput.required = needsStopPrice;
    }

    function setMessage(text, kind) {
      message.textContent = text;
      message.className = "message" + (kind ? " " + kind : "");
    }

    function renderSummary(data) {
      const rows = [
        ["Symbol", data.summary?.symbol],
        ["Side", data.summary?.side],
        ["Type", data.summary?.order_type],
        ["Quantity", data.summary?.quantity],
        ["Price", data.summary?.price],
        ["Stop Price", data.summary?.stop_price],
        ["Order ID", data.response?.orderId],
        ["Status", data.response?.status],
        ["Executed Qty", data.response?.executedQty],
        ["Average Price", data.response?.avgPrice],
      ].filter((row) => row[1] !== undefined && row[1] !== null && row[1] !== "");
      summary.innerHTML = rows.map(([key, value]) => `<dt>${key}</dt><dd>${String(value)}</dd>`).join("");
    }

    async function loadStatus() {
      try {
        const response = await fetch("/api/status");
        const data = await response.json();
        credentialStatus.textContent = data.credentials_configured ? "Configured" : "Missing";
      } catch {
        credentialStatus.textContent = "Unknown";
      }
    }

    orderType.addEventListener("change", updateFields);
    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      button.disabled = true;
      setMessage("Placing order on Binance Futures Testnet...", "");
      summary.innerHTML = "";
      rawResponse.textContent = "{}";

      const payload = Object.fromEntries(new FormData(form).entries());
      try {
        const response = await fetch("/api/order", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        });
        const data = await response.json();
        rawResponse.textContent = JSON.stringify(data, null, 2);
        renderSummary(data);
        if (response.ok && data.ok) {
          setMessage("Order placed successfully.", "success");
        } else {
          setMessage(data.error || "Order failed.", "error");
        }
      } catch (error) {
        setMessage("Request failed: " + error.message, "error");
      } finally {
        button.disabled = false;
      }
    });

    updateFields();
    loadStatus();
  </script>
</body>
</html>
"""


def build_handler(base_url: str, recv_window: int):
    class TradingBotHandler(BaseHTTPRequestHandler):
        server_version = "TradingBotUI/1.0"

        def do_GET(self) -> None:
            if self.path == "/" or self.path.startswith("/?"):
                self._send_html(HTML_PAGE)
                return
            if self.path == "/api/status":
                self._send_json(
                    HTTPStatus.OK,
                    {"credentials_configured": credentials_available()},
                )
                return
            self._send_json(HTTPStatus.NOT_FOUND, {"ok": False, "error": "Not found"})

        def do_POST(self) -> None:
            if self.path != "/api/order":
                self._send_json(HTTPStatus.NOT_FOUND, {"ok": False, "error": "Not found"})
                return

            try:
                body = self._read_json()
                order_request = validate_order_input(
                    symbol=str(body.get("symbol", "")),
                    side=str(body.get("side", "")),
                    order_type=str(body.get("order_type", "")),
                    quantity=str(body.get("quantity", "")),
                    price=clean_optional(body.get("price")),
                    stop_price=clean_optional(body.get("stop_price")),
                )
                api_key, api_secret = get_credentials()
                client = BinanceFuturesClient(
                    api_key=api_key,
                    api_secret=api_secret,
                    base_url=base_url,
                    recv_window=recv_window,
                )
                response = OrderService(client).place_order(**order_request)
                self._send_json(
                    HTTPStatus.OK,
                    {
                        "ok": True,
                        "summary": serialize(order_request),
                        "response": response,
                    },
                )
            except ValidationError as exc:
                logging.getLogger(__name__).warning("UI validation failed: %s", exc)
                self._send_json(
                    HTTPStatus.BAD_REQUEST,
                    {"ok": False, "error": str(exc)},
                )
            except BinanceAPIError as exc:
                logging.getLogger(__name__).exception("UI Binance API error: %s", exc)
                self._send_json(
                    HTTPStatus.BAD_GATEWAY,
                    {"ok": False, "error": str(exc), "payload": exc.payload},
                )
            except NetworkError as exc:
                logging.getLogger(__name__).exception("UI network error: %s", exc)
                self._send_json(
                    HTTPStatus.BAD_GATEWAY,
                    {"ok": False, "error": str(exc)},
                )
            except json.JSONDecodeError:
                self._send_json(
                    HTTPStatus.BAD_REQUEST,
                    {"ok": False, "error": "Request body must be valid JSON"},
                )
            except Exception as exc:
                logging.getLogger(__name__).exception("UI unexpected error: %s", exc)
                self._send_json(
                    HTTPStatus.INTERNAL_SERVER_ERROR,
                    {"ok": False, "error": "Unexpected server error"},
                )

        def log_message(self, format: str, *args: Any) -> None:
            logging.getLogger(__name__).info("HTTP " + format, *args)

        def _read_json(self) -> dict[str, Any]:
            content_length = int(self.headers.get("Content-Length", "0"))
            raw_body = self.rfile.read(content_length).decode("utf-8")
            data = json.loads(raw_body or "{}")
            if not isinstance(data, dict):
                raise json.JSONDecodeError("Expected JSON object", raw_body, 0)
            return data

        def _send_html(self, html: str) -> None:
            body = html.encode("utf-8")
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _send_json(self, status: HTTPStatus, data: dict[str, Any]) -> None:
            body = json.dumps(data, default=str, indent=2).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    return TradingBotHandler


def clean_optional(value: Any) -> str | None:
    if value is None:
        return None
    value_as_string = str(value).strip()
    return value_as_string or None


def serialize(data: dict[str, Any]) -> dict[str, Any]:
    output = {}
    for key, value in data.items():
        if isinstance(value, Decimal):
            output[key] = format(value.normalize(), "f")
        else:
            output[key] = value
    return output


def credentials_available() -> bool:
    try:
        get_credentials()
        return True
    except ValidationError:
        return False


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run the local trading bot web UI.")
    parser.add_argument("--host", default=DEFAULT_HOST, help=f"Host. Default: {DEFAULT_HOST}")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help=f"Port. Default: {DEFAULT_PORT}")
    parser.add_argument(
        "--base-url",
        default=DEFAULT_BASE_URL,
        help=f"Binance Futures base URL. Default: {DEFAULT_BASE_URL}",
    )
    parser.add_argument(
        "--recv-window",
        type=int,
        default=5000,
        help="Binance recvWindow in milliseconds. Default: 5000",
    )
    parser.add_argument(
        "--log-file",
        default="logs/trading_bot_ui.log",
        help="Path to the UI/API log file. Default: logs/trading_bot_ui.log",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    load_env_file()
    setup_logging(args.log_file)
    handler = build_handler(base_url=args.base_url, recv_window=args.recv_window)
    server = ThreadingHTTPServer((args.host, args.port), handler)
    url = f"http://{args.host}:{args.port}"
    print(f"Trading bot UI running at {escape(url)}")
    print("Press Ctrl+C to stop.")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping trading bot UI.")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
