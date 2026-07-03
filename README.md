# Binance Futures Testnet Trading Bot

A small, cleanly-structured Python CLI for placing MARKET, LIMIT, and
STOP-LIMIT orders on Binance **USDT-M Futures Testnet**, with input
validation, structured JSON logging, and retry/error handling for
network and API failures.

```
trading_bot/
  bot/
    client.py          # Binance API wrapper (auth, retries, error translation)
    orders.py           # Order orchestration + request/response formatting
    validators.py        # Input validation -> OrderRequest dataclass
    logging_config.py    # Rotating file handler (JSON) + console handler
    exceptions.py         # ValidationError / APIError / NetworkError
  cli.py                # CLI entry point (Click)
  tests/                # Unit tests (validators + order manager, mocked)
  logs/                 # trading_bot.log written here at runtime
  requirements.txt
  .env.example
```

## Why it's structured this way

- **`validators.py`** never touches the network - it only turns raw CLI
  strings into a validated, typed `OrderRequest`. This is unit-tested in
  isolation (`tests/test_validators.py`).
- **`client.py`** is the only file that imports `binance.Client`. If the
  SDK changes, or the implementation moves to raw REST calls, only this
  file needs to change.
- **`orders.py`** is the seam between the two: it logs the outgoing
  request, calls the client, logs the response or error, and returns a
  plain dict so the CLI layer has zero API-specific knowledge.
- **`cli.py`** only does argument parsing, prompting, and printing.

## A gotcha this bot handles for you

`python-binance`'s `testnet=True` flag reliably redirects the **Spot**
API but has been inconsistent across SDK versions about redirecting the
**Futures** API base URL. `client.py` explicitly overrides
`Client.FUTURES_URL` to `https://testnet.binancefuture.com/fapi` after
construction, so orders don't silently get sent to (or fail against) the
wrong host.

## Setup

1. **Create a Futures Testnet account** at
   [testnet.binancefuture.com](https://testnet.binancefuture.com) and
   log in with GitHub. Futures Testnet uses a separate account/keys from
   Spot Testnet.
2. **Generate API keys** from the testnet dashboard (API Key section).
3. **Install dependencies:**
   ```bash
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1   # PowerShell on Windows
   # source .venv/bin/activate    # macOS/Linux
   pip install -r requirements.txt
   ```
4. **Configure credentials:**
   ```bash
   cp .env.example .env
   # then edit .env and paste your testnet API key/secret
   ```
5. **Fund your testnet account** - the testnet UI has a "Faucet" button
   that credits your account with test USDT.

## Running it

**Market order:**
```bash
python cli.py trade --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01
```

**Limit order:**
```bash
python cli.py trade --symbol BTCUSDT --side SELL --type LIMIT \
    --quantity 0.01 --price 70000 --time-in-force GTC
```

**Stop-limit order (bonus order type):**
```bash
python cli.py trade --symbol BTCUSDT --side SELL --type STOP \
    --quantity 0.01 --price 59000 --stop-price 59500
```

**Check account balance:**
```bash
python cli.py balance
```

**Guided interactive mode (bonus enhanced UX):**
```bash
python cli.py interactive
```

**Dry run** (validates and logs the request, skips the API call -
useful for sanity-checking input without touching the exchange):
```bash
python cli.py trade --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01 --dry-run
```

Every command prints:
1. An order request summary
2. The API's order response (`orderId`, `status`, `executedQty`, `avgPrice`)
3. A clear success/failure line, and exits non-zero on failure

## Logs

All requests, responses, and errors are written as single-line JSON to
`logs/trading_bot.log` (rotated at 2 MB, 5 backups kept), and a
human-readable summary is printed to the console. Example line:

```json
{"timestamp": "2026-07-03 16:40:06", "level": "INFO", "logger": "trading_bot.orders", "message": "order_response", "data": {"orderId": 12345, "status": "FILLED", "executedQty": "0.01", "avgPrice": "65000.00"}}
```

Before submitting, run at least one real MARKET order and one real LIMIT
order without `--dry-run`, then include the resulting `logs/trading_bot.log`
file in the repository or zip. Dry-run logs are useful for development,
but they do not prove that the bot placed orders on Binance Futures Testnet.

## Running the tests

```bash
pytest tests/ -v
```

13 tests cover input validation (valid/invalid symbol, side, order type,
quantity, and conditional price/stop-price requirements) and order
orchestration (market/limit param building, API error handling, and
dry-run behavior), using a mocked client so no network access is needed.

## Assumptions

- Only **USDT-M Futures** are in scope (not Coin-M or Spot).
- `STOP` maps to Binance's stop-**limit** order type (requires both
  `price` and `stopPrice`); a stop-market variant was out of scope for
  the bonus but would be a one-line addition (`type="STOP_MARKET"`,
  drop `price`).
- Quantity/price precision (`stepSize`/`tickSize`) is validated by
  Binance itself; the bot surfaces the resulting `APIError` message
  rather than duplicating the exchange's `LOT_SIZE`/`PRICE_FILTER` rules
  locally, since those rules can change per symbol.
- `time_in_force` defaults to `GTC` and is only relevant for LIMIT/STOP orders.
- API keys are read from environment variables (via `.env`), never
  hardcoded or logged.

## Bonus features included

- **Third order type:** stop-limit (`STOP`).
- **Enhanced CLI UX:** a second `interactive` command with prompts,
  inline validation, and a confirmation step before sending.
- **Retry logic** with exponential backoff on transient network errors.
- **Unit tests** (not required, but they're cheap insurance that the
  validation and order-building logic is actually correct).
