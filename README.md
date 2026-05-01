# Binance Futures Testnet Trading Bot

A command-line trading bot for Binance USDT-M Futures Testnet.  
Supports Market, Limit, and Stop-Market orders with an interactive menu, Pydantic validation, and structured logging.

## Quick Start

```bash
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # add your testnet API key + secret
python cli.py          # launches interactive menu
```

## Documentation

- [Setup & Usage Guide](docs/README.md) — full setup steps, all run commands, example output
- [Architecture](docs/architecture.md) — system design, request lifecycle, data flow diagrams
