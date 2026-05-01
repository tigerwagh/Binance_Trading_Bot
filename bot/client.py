import hashlib
import hmac
import time
from typing import Any, Dict, Optional
from urllib.parse import urlencode

import requests

from .logging_config import get_logger

logger = get_logger(__name__)

BASE_URL = "https://testnet.binancefuture.com"


class BinanceAPIError(Exception):
    def __init__(self, code: int, message: str):
        self.code = code
        self.message = message
        super().__init__(f"Binance API error {code}: {message}")


class BinanceClient:
    def __init__(self, api_key: str, api_secret: str, timeout: int = 10):
        self.api_key = api_key
        self.api_secret = api_secret
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update({"X-MBX-APIKEY": self.api_key})

    def _sign(self, params: Dict[str, Any]) -> Dict[str, Any]:
        params["timestamp"] = int(time.time() * 1000)
        query_string = urlencode(params)
        signature = hmac.new(
            self.api_secret.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        params["signature"] = signature
        return params

    def _request(
        self,
        method: str,
        endpoint: str,
        params: Optional[Dict[str, Any]] = None,
        signed: bool = False,
    ) -> Dict[str, Any]:
        url = f"{BASE_URL}{endpoint}"
        params = params or {}

        if signed:
            params = self._sign(params)

        logger.debug("REQUEST %s %s | params=%s", method.upper(), endpoint, params)

        try:
            response = self.session.request(
                method, url, params=params, timeout=self.timeout
            )
        except requests.exceptions.ConnectionError as exc:
            logger.error("Network error connecting to %s: %s", url, exc)
            raise ConnectionError(f"Cannot reach Binance testnet: {exc}") from exc
        except requests.exceptions.Timeout as exc:
            logger.error("Request timed out for %s: %s", url, exc)
            raise TimeoutError(f"Request timed out after {self.timeout}s") from exc

        logger.debug(
            "RESPONSE %s %s | status=%s body=%s",
            method.upper(), endpoint, response.status_code, response.text[:500],
        )

        data = response.json()

        if isinstance(data, dict) and "code" in data and data["code"] != 200:
            raise BinanceAPIError(data["code"], data.get("msg", "Unknown error"))

        if not response.ok:
            raise BinanceAPIError(response.status_code, response.text)

        return data

    def get_exchange_info(self, symbol: str) -> Dict[str, Any]:
        return self._request("GET", "/fapi/v1/exchangeInfo", params={"symbol": symbol.upper()})

    def get_account(self) -> Dict[str, Any]:
        return self._request("GET", "/fapi/v2/account", signed=True)

    def place_order(self, **order_params) -> Dict[str, Any]:
        return self._request("POST", "/fapi/v1/order", params=order_params, signed=True)
