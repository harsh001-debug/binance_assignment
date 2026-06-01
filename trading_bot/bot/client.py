from __future__ import annotations

import hashlib
import hmac
import json
import logging
import socket
import time
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


class BinanceAPIError(Exception):
    """Raised when Binance returns a non-success response."""

    def __init__(self, status_code: int, message: str, payload: Any | None = None):
        self.status_code = status_code
        self.payload = payload
        super().__init__(f"Binance API error {status_code}: {message}")


class NetworkError(Exception):
    """Raised when a request cannot reach Binance."""


class BinanceFuturesClient:
    """Minimal Binance USDT-M Futures REST client."""

    def __init__(
        self,
        api_key: str,
        api_secret: str,
        base_url: str,
        recv_window: int = 5000,
        timeout: int = 15,
    ) -> None:
        self.api_key = api_key
        self.api_secret = api_secret.encode("utf-8")
        self.base_url = base_url.rstrip("/")
        self.recv_window = recv_window
        self.timeout = timeout
        self.logger = logging.getLogger(__name__)

    def new_order(self, params: dict[str, str]) -> dict[str, Any]:
        return self._request("POST", "/fapi/v1/order", params=params, signed=True)

    def _request(
        self,
        method: str,
        path: str,
        params: dict[str, Any] | None = None,
        signed: bool = False,
    ) -> dict[str, Any]:
        request_params = dict(params or {})
        headers = {"X-MBX-APIKEY": self.api_key}

        if signed:
            request_params["timestamp"] = int(time.time() * 1000)
            request_params["recvWindow"] = self.recv_window
            request_params["signature"] = self._sign(request_params)

        sanitized_params = self._sanitize_params(request_params)
        self.logger.info(
            "API request method=%s path=%s params=%s",
            method,
            path,
            sanitized_params,
        )

        url = self._build_url(path, request_params)
        request = Request(url=url, headers=headers, method=method)

        try:
            with urlopen(request, timeout=self.timeout) as response:
                status_code = response.getcode()
                raw_body = response.read().decode("utf-8")
        except HTTPError as exc:
            status_code = exc.code
            raw_body = exc.read().decode("utf-8")
        except (URLError, TimeoutError, socket.timeout) as exc:
            self.logger.error("Network failure method=%s path=%s error=%s", method, path, exc)
            raise NetworkError(str(exc)) from exc

        payload = self._decode_response(raw_body)
        self.logger.info(
            "API response status_code=%s path=%s body=%s",
            status_code,
            path,
            payload,
        )

        if status_code < 200 or status_code >= 300:
            message = self._extract_error_message(payload)
            raise BinanceAPIError(status_code, message, payload)

        if not isinstance(payload, dict):
            raise BinanceAPIError(status_code, "Unexpected non-object API response", payload)

        return payload

    def _build_url(self, path: str, params: dict[str, Any]) -> str:
        query_string = urlencode(params, doseq=True)
        if query_string:
            return f"{self.base_url}{path}?{query_string}"
        return f"{self.base_url}{path}"

    def _sign(self, params: dict[str, Any]) -> str:
        query_string = urlencode(params, doseq=True)
        return hmac.new(
            self.api_secret,
            query_string.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()

    @staticmethod
    def _decode_response(raw_body: str) -> Any:
        try:
            return json.loads(raw_body)
        except ValueError:
            return raw_body

    @staticmethod
    def _extract_error_message(payload: Any) -> str:
        if isinstance(payload, dict):
            code = payload.get("code")
            msg = payload.get("msg", "Unknown Binance error")
            return f"{code}: {msg}" if code is not None else str(msg)
        return str(payload)

    @staticmethod
    def _sanitize_params(params: dict[str, Any]) -> dict[str, Any]:
        redacted = {}
        for key, value in params.items():
            if key.lower() in {"signature", "apikey", "api_key", "secret", "api_secret"}:
                redacted[key] = "***REDACTED***"
            else:
                redacted[key] = value
        return redacted
