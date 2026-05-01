# Binance Futures Testnet Trading Bot

A command-line trading bot for Binance USDT-M Futures Testnet.  
Supports Market, Limit, and Stop-Market orders with an interactive menu, structured logging, Pydantic validation, and clean error handling.

---

## Setup

### 1. Get Testnet API Credentials

1. Go to [https://testnet.binancefuture.com](https://testnet.binancefuture.com)
2. Log in with **GitHub**
3. On the dashboard, click **"Generate HMAC_SHA256 Key"**
4. Copy your **API Key** and **Secret Key**

> Make sure **Enable Futures** permission is checked when editing the key.

### 2. Configure Environment

```bash
cp .env.example .env
```

Edit `.env` and paste your credentials:

```
BINANCE_API_KEY=your_api_key
BINANCE_API_SECRET=your_api_secret
```

### 3. Create Virtual Environment and Install Dependencies

```bash
python3 -m venv venv
source venv/bin/activate        # Mac/Linux
venv\Scripts\activate           # Windows

pip install -r requirements.txt
```

> Requires Python 3.10+

---

## How to Run

### Interactive Menu Mode (Recommended)

Launch the bot with no arguments to enter the interactive menu:

```bash
python cli.py
```

You will see:

```
  ╔══════════════════════════════════════════╗
  ║    Binance Futures Testnet Trading Bot   ║
  ╚══════════════════════════════════════════╝

  ┌─────────────────────────────┐
  │         MAIN MENU           │
  ├─────────────────────────────┤
  │  1.  Place Market Order      │
  │  2.  Place Limit Order       │
  │  3.  Place Stop-Market Order │
  │  4.  View Account Balance    │
  │  5.  Exit                    │
  └─────────────────────────────┘

  Select option [1-5]:
```

The bot will guide you through each step with prompts and inline validation messages.

---

### Direct CLI Mode

You can also pass all arguments directly as flags — useful for scripting.

#### Place a Market Order

```bash
# BUY 0.001 BTC at market price
python cli.py market --symbol BTCUSDT --side BUY --quantity 0.001

# SELL 0.001 BTC at market price
python cli.py market --symbol BTCUSDT --side SELL --quantity 0.001
```

#### Place a Limit Order

```bash
# BUY 0.001 BTC at $60,000 (GTC — stays open until filled)
python cli.py limit --symbol BTCUSDT --side BUY --quantity 0.001 --price 60000

# SELL 0.001 BTC at $70,000 with IOC time-in-force
python cli.py limit --symbol BTCUSDT --side SELL --quantity 0.001 --price 70000 --tif IOC
```

#### Place a Stop-Market Order (Bonus Order Type)

```bash
# Triggers a SELL market order when BTC drops to $58,000
python cli.py stop-market --symbol BTCUSDT --side SELL --quantity 0.001 --stop-price 58000
```

#### Check Account Balance

```bash
python cli.py account
```

#### Get Help

```bash
python cli.py --help
python cli.py market --help
python cli.py limit --help
python cli.py stop-market --help
```

---

## Example Output

```
──────────────────────────────────────────────────
  ORDER REQUEST SUMMARY
──────────────────────────────────────────────────
  Symbol     : BTCUSDT
  Side       : BUY
  Type       : MARKET
  Quantity   : 0.001
──────────────────────────────────────────────────

──────────────────────────────────────────────────
  ORDER RESPONSE
──────────────────────────────────────────────────
  Order ID      : 13096433370
  Status        : NEW
  Symbol        : BTCUSDT
  Side          : BUY
  Type          : MARKET
  Orig Qty      : 0.0010
  Executed Qty  : 0.0000
  Avg Price     : 0.00
  Price         : 0.00
──────────────────────────────────────────────────

  SUCCESS: Market order placed.
```

> Note: The Binance Futures Testnet returns `status: NEW` for market orders in the immediate response — this is a known testnet behaviour. Orders are accepted and matched by the exchange.

---

## Project Structure

```
Binance_Trading_Bot/
  bot/
    __init__.py
    client.py          # Binance REST API wrapper — HMAC signing, HTTP, error handling
    orders.py          # Order placement logic — builds params, calls client
    validators.py      # Pydantic OrderRequest model — type-safe input validation
    logging_config.py  # Rotating file + console logger (5 MB, daily files)
  docs/
    README.md          # This file — setup and usage guide
    architecture.md    # System design and data flow
  cli.py               # CLI entry point — interactive menu + direct flag mode
  .env.example         # API credential template
  requirements.txt
  logs/                # Auto-created — one log file per day
```

---

## Logging

Logs are written to `logs/trading_bot_YYYYMMDD.log`.

| Level | What is logged |
|---|---|
| DEBUG | Full API request params, response body, validation details |
| INFO | Order placed/succeeded with orderId, status, executedQty |
| ERROR | Validation failures, API errors, network failures |

View live logs:

```bash
tail -f logs/trading_bot_$(date +%Y%m%d).log
```

View only order activity:

```bash
grep -E "Placing|placed successfully" logs/trading_bot_$(date +%Y%m%d).log
```

---

## Validation

All input is validated using a **Pydantic `OrderRequest` model** before any API call is made:

| Field | Rule |
|---|---|
| `symbol` | Alphanumeric only, auto-uppercased |
| `side` | Must be `BUY` or `SELL` |
| `order_type` | Must be `MARKET`, `LIMIT`, or `STOP_MARKET` |
| `quantity` | Must be `> 0` |
| `price` | Required and `> 0` for `LIMIT` orders |
| `stop_price` | Required and `> 0` for `STOP_MARKET` orders |
| `time_in_force` | Must be `GTC`, `IOC`, or `FOK` |

---

## Error Handling

| Scenario | Behaviour |
|---|---|
| Missing/invalid API keys | Exits immediately with clear message |
| Invalid input | Pydantic `ValidationError` — field + reason printed and logged |
| Binance API error (e.g. `-2019` insufficient margin) | Error code + message printed and logged |
| Network failure / timeout | Friendly message printed; full detail in log file |

---

## Assumptions

- All orders target the **USDT-M Futures Testnet** (`https://testnet.binancefuture.com`)
- Minimum quantity for BTCUSDT on the testnet is `0.001`
- The bot does **not** manage leverage or positions — set leverage on the testnet dashboard before trading
- Testnet credentials are **not** valid on the live Binance exchange
