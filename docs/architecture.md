# Architecture

## Overview

The bot is split into four layers: CLI, validation, order logic, and API client. Each layer has a single responsibility and communicates only with the layer below it.

```
User Input (terminal)
       │
       ▼
┌─────────────────────────────────────────────────┐
│  cli.py  —  Presentation Layer                  │
│  - Interactive menu mode (prompted input)        │
│  - Direct flag mode (--symbol, --side, etc.)     │
│  - Renders order summary and response tables     │
│  - Handles user-facing error messages            │
└─────────────────────────────────────────────────┘
       │
       ▼
┌─────────────────────────────────────────────────┐
│  bot/validators.py  —  Validation Layer          │
│  - Pydantic OrderRequest model                   │
│  - Enforces types, constraints, and cross-field  │
│    rules (e.g. price required for LIMIT)         │
│  - Raises ValidationError before any API call    │
└─────────────────────────────────────────────────┘
       │
       ▼
┌─────────────────────────────────────────────────┐
│  bot/orders.py  —  Business Logic Layer          │
│  - Receives validated OrderRequest object        │
│  - Builds exchange-specific parameter dict       │
│  - Calls BinanceClient and logs outcomes         │
└─────────────────────────────────────────────────┘
       │
       ▼
┌─────────────────────────────────────────────────┐
│  bot/client.py  —  API Layer                     │
│  - HMAC-SHA256 request signing                   │
│  - HTTP requests via requests.Session            │
│  - Handles network errors and API error codes    │
│  - Logs every raw request and response           │
└─────────────────────────────────────────────────┘
       │
       │  HTTPS  POST /fapi/v1/order
       ▼
  Binance Futures Testnet
  testnet.binancefuture.com
```

---

## File Responsibilities

| File | Layer | Responsibility |
|---|---|---|
| `cli.py` | Presentation | User input, menus, output formatting |
| `bot/validators.py` | Validation | Pydantic model, input constraints |
| `bot/orders.py` | Business Logic | Order params, API orchestration |
| `bot/client.py` | API | HTTP, signing, error handling |
| `bot/logging_config.py` | Cross-cutting | Logger setup for all modules |

---

## Request Lifecycle

```
1. User runs: python cli.py market --symbol BTCUSDT --side BUY --quantity 0.001

2. cli.py
   └── Reads and displays ORDER REQUEST SUMMARY
   └── Calls place_order(client, "BTCUSDT", "BUY", "MARKET", 0.001)

3. bot/orders.py → bot/validators.py
   └── Creates OrderRequest(symbol="BTCUSDT", side="BUY", ...)
   └── Pydantic validates all fields
   └── Returns typed OrderRequest object (or raises ValidationError)

4. bot/orders.py
   └── Builds params dict: {symbol, side, type, quantity}
   └── Logs: "Placing BUY MARKET order | ..."
   └── Calls client.place_order(**params)

5. bot/client.py
   └── Adds timestamp to params
   └── Signs params with HMAC-SHA256 using API secret
   └── Logs full request (DEBUG level)
   └── Sends: POST https://testnet.binancefuture.com/fapi/v1/order
   └── Logs full response (DEBUG level)
   └── Raises BinanceAPIError if response contains error code

6. bot/orders.py
   └── Logs: "Order placed successfully | orderId=... status=..."
   └── Returns response dict to cli.py

7. cli.py
   └── Renders ORDER RESPONSE table
   └── Prints SUCCESS message
```

---

## Authentication — HMAC-SHA256

Every signed request follows this flow:

```
params = { symbol, side, type, quantity, timestamp }
query_string = urlencode(params)
signature = HMAC_SHA256(secret_key, query_string)
params["signature"] = signature

POST /fapi/v1/order?...&signature=<sig>
Headers: { X-MBX-APIKEY: api_key }
```

The timestamp prevents replay attacks (Binance rejects requests older than 5 seconds by default).

---

## Validation Model

```python
class OrderRequest(BaseModel):
    symbol: str                              # auto-uppercased, alphanumeric
    side: Literal["BUY", "SELL"]
    order_type: Literal["MARKET", "LIMIT", "STOP_MARKET"]
    quantity: float = Field(gt=0)
    price: Optional[float] = Field(gt=0)    # required for LIMIT
    stop_price: Optional[float] = Field(gt=0)  # required for STOP_MARKET
    time_in_force: Literal["GTC", "IOC", "FOK"] = "GTC"
```

Cross-field rules are enforced by a `@model_validator` that runs after all individual fields are validated.

---

## Logging Architecture

```
bot/logging_config.py
  └── get_logger(name)
        ├── FileHandler  → logs/trading_bot_YYYYMMDD.log  (DEBUG+, 5MB rotating)
        └── StreamHandler → terminal  (INFO+ only)
```

Every module calls `get_logger(__name__)` — so log lines identify their source:

```
2026-05-01 17:49:17 | INFO  | bot.orders  | Placing BUY MARKET order | ...
2026-05-01 17:49:17 | DEBUG | bot.client  | REQUEST POST /fapi/v1/order | ...
2026-05-01 17:49:18 | DEBUG | bot.client  | RESPONSE POST /fapi/v1/order | status=200 ...
2026-05-01 17:49:18 | INFO  | bot.orders  | Order placed successfully | orderId=...
```

---

## Order Types

| Type | Behaviour | Required Fields |
|---|---|---|
| `MARKET` | Fills immediately at current market price | symbol, side, quantity |
| `LIMIT` | Sits on order book until price is reached | symbol, side, quantity, price, timeInForce |
| `STOP_MARKET` | Triggers a market order when stop price is hit | symbol, side, quantity, stopPrice |

---

## Error Handling Strategy

```
ValidationError   → caught in cli.py → shown in yellow, logged as ERROR
BinanceAPIError   → caught in cli.py → shown in red with code, logged as ERROR
ConnectionError   → caught in cli.py → shown in red, logged as ERROR
TimeoutError      → caught in cli.py → shown in red, logged as ERROR
```

Errors are always surfaced to the user with a plain-language message and simultaneously written to the log file with full detail for debugging.
