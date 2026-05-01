import os
import sys

import click
from dotenv import load_dotenv

load_dotenv()

from bot.client import BinanceClient, BinanceAPIError
from bot.orders import place_order
from bot.validators import ValidationError

VALID_SIDES = {"BUY", "SELL"}
from bot.logging_config import get_logger

logger = get_logger("cli")


def _get_client() -> BinanceClient:
    api_key = os.getenv("BINANCE_API_KEY", "").strip()
    api_secret = os.getenv("BINANCE_API_SECRET", "").strip()

    if not api_key or not api_secret:
        click.secho(
            "  ERROR: BINANCE_API_KEY and BINANCE_API_SECRET must be set in your .env file.",
            fg="red", err=True,
        )
        sys.exit(1)

    return BinanceClient(api_key, api_secret)


def _print_order_summary(
    symbol: str,
    side: str,
    order_type: str,
    quantity: float,
    price: float | None,
    stop_price: float | None,
) -> None:
    click.echo("\n" + "─" * 50)
    click.secho("  ORDER REQUEST SUMMARY", bold=True)
    click.echo("─" * 50)
    click.echo(f"  Symbol     : {symbol.upper()}")
    click.echo(f"  Side       : {side.upper()}")
    click.echo(f"  Type       : {order_type.upper()}")
    click.echo(f"  Quantity   : {quantity}")
    if price is not None:
        click.echo(f"  Price      : {price}")
    if stop_price is not None:
        click.echo(f"  Stop Price : {stop_price}")
    click.echo("─" * 50 + "\n")


def _print_order_response(response: dict) -> None:
    click.echo("─" * 50)
    click.secho("  ORDER RESPONSE", bold=True)
    click.echo("─" * 50)
    click.echo(f"  Order ID      : {response.get('orderId', 'N/A')}")
    click.echo(f"  Status        : {response.get('status', 'N/A')}")
    click.echo(f"  Symbol        : {response.get('symbol', 'N/A')}")
    click.echo(f"  Side          : {response.get('side', 'N/A')}")
    click.echo(f"  Type          : {response.get('type', 'N/A')}")
    click.echo(f"  Orig Qty      : {response.get('origQty', 'N/A')}")
    click.echo(f"  Executed Qty  : {response.get('executedQty', 'N/A')}")
    click.echo(f"  Avg Price     : {response.get('avgPrice', 'N/A')}")
    click.echo(f"  Price         : {response.get('price', 'N/A')}")
    click.echo("─" * 50)


def _handle_order_errors(exc: Exception) -> None:
    if isinstance(exc, ValidationError):
        click.secho(f"\n  VALIDATION ERROR: {exc}", fg="yellow")
    elif isinstance(exc, BinanceAPIError):
        click.secho(f"\n  API ERROR [{exc.code}]: {exc.message}", fg="red")
    elif isinstance(exc, (ConnectionError, TimeoutError)):
        click.secho(f"\n  NETWORK ERROR: {exc}", fg="red")


# ─── Interactive helpers ───────────────────────────────────────────────────────

def _prompt_symbol() -> str:
    while True:
        symbol = click.prompt("  Symbol (e.g. BTCUSDT)").strip().upper()
        if symbol.isalnum():
            return symbol
        click.secho("  Invalid symbol. Use only letters and numbers (e.g. BTCUSDT).", fg="yellow")


def _prompt_side() -> str:
    while True:
        side = click.prompt("  Side [BUY/SELL]").strip().upper()
        if side in VALID_SIDES:
            return side
        click.secho("  Invalid side. Enter BUY or SELL.", fg="yellow")


def _prompt_quantity() -> float:
    while True:
        try:
            qty = float(click.prompt("  Quantity"))
            if qty > 0:
                return qty
            click.secho("  Quantity must be greater than 0.", fg="yellow")
        except ValueError:
            click.secho("  Enter a valid number (e.g. 0.001).", fg="yellow")


def _prompt_price(label: str = "Limit price") -> float:
    while True:
        try:
            price = float(click.prompt(f"  {label}"))
            if price > 0:
                return price
            click.secho("  Price must be greater than 0.", fg="yellow")
        except ValueError:
            click.secho("  Enter a valid number (e.g. 60000).", fg="yellow")


def _print_header() -> None:
    click.clear()
    click.echo()
    click.secho("  ╔══════════════════════════════════════════╗", fg="cyan", bold=True)
    click.secho("  ║    Binance Futures Testnet Trading Bot   ║", fg="cyan", bold=True)
    click.secho("  ╚══════════════════════════════════════════╝", fg="cyan", bold=True)
    click.echo()


def _print_menu() -> None:
    click.echo("  ┌─────────────────────────────┐")
    click.secho("  │         MAIN MENU           │", bold=True)
    click.echo("  ├─────────────────────────────┤")
    click.echo("  │  1.  Place Market Order      │")
    click.echo("  │  2.  Place Limit Order       │")
    click.echo("  │  3.  Place Stop-Market Order │")
    click.echo("  │  4.  View Account Balance    │")
    click.echo("  │  5.  Exit                    │")
    click.echo("  └─────────────────────────────┘")
    click.echo()


def _interactive_market(client: BinanceClient) -> None:
    click.secho("\n  ── Market Order ─────────────────────────", bold=True)
    symbol = _prompt_symbol()
    side = _prompt_side()
    quantity = _prompt_quantity()

    _print_order_summary(symbol, side, "MARKET", quantity, None, None)

    if not click.confirm("  Confirm order?", default=False):
        click.secho("  Order cancelled.", fg="yellow")
        return

    try:
        response = place_order(client, symbol, side, "MARKET", quantity)
        _print_order_response(response)
        click.secho("\n  SUCCESS: Market order placed.", fg="green", bold=True)
    except Exception as exc:
        _handle_order_errors(exc)


def _interactive_limit(client: BinanceClient) -> None:
    click.secho("\n  ── Limit Order ──────────────────────────", bold=True)
    symbol = _prompt_symbol()
    side = _prompt_side()
    quantity = _prompt_quantity()
    price = _prompt_price("Limit price")

    click.echo("  Time-in-Force:")
    click.echo("    1. GTC — Good Till Cancelled (stays open until filled or cancelled)")
    click.echo("    2. IOC — Immediate or Cancel (fill what you can right now, cancel rest)")
    click.echo("    3. FOK — Fill or Kill (fill everything instantly or cancel entirely)")
    tif_map = {"1": "GTC", "2": "IOC", "3": "FOK"}
    while True:
        choice = click.prompt("  Select [1/2/3]", default="1")
        if choice in tif_map:
            tif = tif_map[choice]
            break
        click.secho("  Enter 1, 2, or 3.", fg="yellow")

    _print_order_summary(symbol, side, "LIMIT", quantity, price, None)
    click.echo(f"  Time-in-Force : {tif}\n")

    if not click.confirm("  Confirm order?", default=False):
        click.secho("  Order cancelled.", fg="yellow")
        return

    try:
        response = place_order(client, symbol, side, "LIMIT", quantity, price=price, time_in_force=tif)
        _print_order_response(response)
        click.secho("\n  SUCCESS: Limit order placed.", fg="green", bold=True)
    except Exception as exc:
        _handle_order_errors(exc)


def _interactive_stop_market(client: BinanceClient) -> None:
    click.secho("\n  ── Stop-Market Order ────────────────────", bold=True)
    click.echo("  A stop-market order triggers a market order when price hits your stop level.")
    click.echo()
    symbol = _prompt_symbol()
    side = _prompt_side()
    quantity = _prompt_quantity()
    stop_price = _prompt_price("Stop trigger price")

    _print_order_summary(symbol, side, "STOP_MARKET", quantity, None, stop_price)

    if not click.confirm("  Confirm order?", default=False):
        click.secho("  Order cancelled.", fg="yellow")
        return

    try:
        response = place_order(client, symbol, side, "STOP_MARKET", quantity, stop_price=stop_price)
        _print_order_response(response)
        click.secho("\n  SUCCESS: Stop-market order placed.", fg="green", bold=True)
    except Exception as exc:
        _handle_order_errors(exc)


def _interactive_account(client: BinanceClient) -> None:
    click.secho("\n  ── Account Balances ─────────────────────", bold=True)
    try:
        data = client.get_account()
        assets = [a for a in data.get("assets", []) if float(a.get("walletBalance", 0)) > 0]
        click.echo()
        click.echo("  " + "─" * 46)
        click.echo(f"  {'Asset':<10} {'Wallet Balance':<20} {'Unrealized PnL'}")
        click.echo("  " + "─" * 46)
        if not assets:
            click.echo("  No assets with positive balance.")
        for a in assets:
            click.echo(
                f"  {a['asset']:<10} {a['walletBalance']:<20} {a.get('unrealizedProfit', '0')}"
            )
        click.echo("  " + "─" * 46)
    except BinanceAPIError as exc:
        click.secho(f"\n  API ERROR [{exc.code}]: {exc.message}", fg="red")


# ─── CLI commands ──────────────────────────────────────────────────────────────

@click.group(invoke_without_command=True)
@click.pass_context
def cli(ctx):
    """Binance Futures Testnet Trading Bot

    Run without arguments to enter interactive menu mode.
    """
    if ctx.invoked_subcommand is None:
        _run_interactive()


def _run_interactive() -> None:
    client = _get_client()
    _print_header()

    handlers = {
        "1": _interactive_market,
        "2": _interactive_limit,
        "3": _interactive_stop_market,
        "4": _interactive_account,
    }

    while True:
        _print_menu()
        choice = click.prompt("  Select option [1-5]").strip()

        if choice == "5":
            click.secho("\n  Goodbye!\n", fg="cyan")
            break
        elif choice in handlers:
            handlers[choice](client)
            click.echo()
            click.pause("  Press any key to return to menu...")
            _print_header()
        else:
            click.secho("  Invalid option. Please enter a number from 1 to 5.", fg="yellow")


@cli.command()
@click.option("--symbol", required=True, help="Trading pair, e.g. BTCUSDT")
@click.option("--side", required=True, type=click.Choice(["BUY", "SELL"], case_sensitive=False))
@click.option("--quantity", required=True, type=float)
def market(symbol: str, side: str, quantity: float):
    """Place a MARKET order."""
    _print_order_summary(symbol, side, "MARKET", quantity, None, None)
    client = _get_client()
    try:
        response = place_order(client, symbol, side, "MARKET", quantity)
        _print_order_response(response)
        click.secho("\n  SUCCESS: Market order placed.", fg="green", bold=True)
    except Exception as exc:
        _handle_order_errors(exc)
        sys.exit(1)


@cli.command()
@click.option("--symbol", required=True, help="Trading pair, e.g. BTCUSDT")
@click.option("--side", required=True, type=click.Choice(["BUY", "SELL"], case_sensitive=False))
@click.option("--quantity", required=True, type=float)
@click.option("--price", required=True, type=float, help="Limit price")
@click.option("--tif", default="GTC", type=click.Choice(["GTC", "IOC", "FOK"], case_sensitive=False), show_default=True)
def limit(symbol: str, side: str, quantity: float, price: float, tif: str):
    """Place a LIMIT order."""
    _print_order_summary(symbol, side, "LIMIT", quantity, price, None)
    client = _get_client()
    try:
        response = place_order(client, symbol, side, "LIMIT", quantity, price=price, time_in_force=tif)
        _print_order_response(response)
        click.secho("\n  SUCCESS: Limit order placed.", fg="green", bold=True)
    except Exception as exc:
        _handle_order_errors(exc)
        sys.exit(1)


@cli.command()
@click.option("--symbol", required=True, help="Trading pair, e.g. BTCUSDT")
@click.option("--side", required=True, type=click.Choice(["BUY", "SELL"], case_sensitive=False))
@click.option("--quantity", required=True, type=float)
@click.option("--stop-price", "stop_price", required=True, type=float, help="Stop trigger price")
def stop_market(symbol: str, side: str, quantity: float, stop_price: float):
    """Place a STOP_MARKET order."""
    _print_order_summary(symbol, side, "STOP_MARKET", quantity, None, stop_price)
    client = _get_client()
    try:
        response = place_order(client, symbol, side, "STOP_MARKET", quantity, stop_price=stop_price)
        _print_order_response(response)
        click.secho("\n  SUCCESS: Stop-market order placed.", fg="green", bold=True)
    except Exception as exc:
        _handle_order_errors(exc)
        sys.exit(1)


@cli.command()
def account():
    """Show futures account balances."""
    client = _get_client()
    _interactive_account(client)


if __name__ == "__main__":
    cli()
