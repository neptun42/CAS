<div align="center">

# C.A.S — Crypto And Stars

### Open-source payment system for Telegram bots

Accept cryptocurrency (via Crypto Bot API) and Telegram Stars payments in your bots.

[![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)](https://python.org)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![aiohttp](https://img.shields.io/badge/aiohttp-3.9+-red.svg)](https://docs.aiohttp.org)
[![aiogram](https://img.shields.io/badge/aiogram-3.7+-orange.svg)](https://aiogram.dev)

</div>

---

## Features

- **Crypto payments** — Create invoices, transfers, checks via [Crypto Bot API](https://help.send.tg/en/articles/10279948-crypto-pay-api)
- **Telegram Stars** — Accept Stars payments via Bot API (`currency: XTR`)
- **Webhook security** — HMAC-SHA256 signature verification with replay attack protection
- **Type-safe** — Full type hints with Pydantic v2 models
- **Async-first** — Built on `aiohttp` and `aiogram` 3.x
- **Framework-agnostic core** — Crypto client works standalone; Stars integrates with aiogram

## Supported Crypto Assets

`USDT` · `TON` · `BTC` · `ETH` · `LTC` · `BNB` · `TRX` · `USDC`

## Installation

```bash
pip install cas-payments
```

Or from source:

```bash
git clone https://github.com/cas-payments/CAS.git
cd CAS
pip install -e .
```

## Quick Start

### Crypto Payments

```python
import asyncio
from cas import CryptoPayClient, CryptoAsset

async def main():
    async with CryptoPayClient("YOUR_CRYPTO_PAY_TOKEN") as client:
        # Check app info
        app = await client.get_me()
        print(f"App: {app.name}")

        # Create invoice
        invoice = await client.create_invoice(
            amount=5.0,
            asset=CryptoAsset.USDT,
            description="Premium subscription",
            payload="user_123_premium",
        )
        print(f"Pay URL: {invoice.bot_invoice_url}")

        # Check balance
        balances = await client.get_balance()
        for b in balances:
            print(f"{b.currency}: {b.available}")

asyncio.run(main())
```

### Telegram Stars Payments

```python
import asyncio
from aiogram import Bot, Dispatcher
from aiogram.types import LabeledPrice
from cas import StarsPaymentHandler

async def main():
    bot = Bot(token="YOUR_BOT_TOKEN")
    dp = Dispatcher()

    stars = StarsPaymentHandler(bot)
    dp.include_router(stars.router)

    @stars.on_pre_checkout
    async def on_pre_checkout(query):
        return True  # approve payment

    @stars.on_success
    async def on_success(message, payment):
        await message.answer(f"Paid {payment.total_amount} Stars!")

    # Send invoice
    await stars.send_invoice(
        chat_id=123456789,
        title="Premium",
        description="Premium subscription",
        prices=[LabeledPrice(label="Premium", amount=50)],  # 50 Stars
        payload="premium_50",
    )

    await dp.start_polling(bot)

asyncio.run(main())
```

### Unified Payment Manager

```python
from cas import CASConfig, PaymentManager

config = CASConfig.from_env()  # reads from environment
manager = PaymentManager(config, bot=bot)

# Crypto invoice
invoice = await manager.create_crypto_invoice(amount=1.0, asset=CryptoAsset.USDT)

# Stars invoice
await manager.create_stars_invoice(
    chat_id=123456789,
    title="Premium",
    description="Get premium",
    stars_amount=50,
    payload="premium",
)
```

## Webhook Setup (Crypto Payments)

```python
from aiohttp import web
from cas import CryptoWebhookHandler

handler = CryptoWebhookHandler("YOUR_CRYPTO_PAY_TOKEN")

@handler.on("invoice_paid")
async def on_paid(update):
    print(f"Invoice {update.payload.invoice_id} paid: {update.payload.amount} {update.payload.asset}")

async def webhook(request: web.Request):
    signature = request.headers.get("crypto-pay-api-signature", "")
    body = await request.read()
    try:
        await handler.process(body, signature)
        return web.Response(status=200)
    except Exception:
        return web.Response(status=403)

app = web.Application()
app.router.add_post("/your-secret-webhook-path", webhook)
web.run_app(app, port=8080)
```

Set the webhook URL in @CryptoBot → Crypto Pay → My Apps → Webhooks.

## Environment Variables

| Variable | Description | Required |
|---|---|---|
| `CRYPTO_PAY_TOKEN` | Crypto Bot API token | For crypto payments |
| `TELEGRAM_BOT_TOKEN` | Telegram bot token | For Stars payments |
| `CRYPTO_TESTNET` | Set to `true` for testnet | No |
| `WEBHOOK_BASE_URL` | HTTPS URL for webhooks | For webhooks |
| `WEBHOOK_SECRET_PATH` | Secret path for webhook endpoint | Recommended |
| `WEBHOOK_HOST` | Webhook server host (default: `0.0.0.0`) | No |
| `WEBHOOK_PORT` | Webhook server port (default: `8080`) | No |

## Security

- **Webhook verification**: HMAC-SHA256 signature validation using `crypto-pay-api-signature` header
- **Replay protection**: Duplicate `update_id` detection and `request_date` freshness check (5-minute window)
- **Timing-safe comparisons**: All signature comparisons use `hmac.compare_digest`
- **Input validation**: All API parameters validated before sending requests
- **No hardcoded secrets**: All tokens loaded from environment variables
- **HTTPS enforcement**: Webhook URLs must use HTTPS

## API Reference

### CryptoPayClient

| Method | Description |
|---|---|
| `get_me()` | Get app info |
| `create_invoice(amount, asset, ...)` | Create a crypto invoice |
| `delete_invoice(invoice_id)` | Delete an invoice |
| `create_check(asset, amount, ...)` | Create a check |
| `delete_check(check_id)` | Delete a check |
| `transfer(user_id, asset, amount, spend_id, ...)` | Send crypto to a user |
| `get_invoices(...)` | List invoices |
| `get_transfers(...)` | List transfers |
| `get_checks(...)` | List checks |
| `get_balance()` | Get app balances |
| `get_exchange_rates()` | Get exchange rates |
| `get_currencies()` | Get supported currencies |
| `get_stats(...)` | Get app statistics |

### StarsPaymentHandler

| Method | Description |
|---|---|
| `send_invoice(chat_id, title, ...)` | Send a Stars invoice |
| `create_invoice_link(title, ...)` | Create an invoice link |
| `refund(user_id, charge_id)` | Refund a Stars payment |
| `on_pre_checkout(func)` | Register pre-checkout handler |
| `on_success(func)` | Register success handler |

## Running Tests

```bash
pip install -e ".[dev]"
pytest -v
```

## License

[MIT](LICENSE) — Free for commercial and personal use.

## Contributing

Pull requests welcome. Please open an issue first to discuss changes.

## Links

- [Crypto Pay API Docs](https://help.send.tg/en/articles/10279948-crypto-pay-api)
- [Telegram Stars Payments](https://core.telegram.org/bots/payments-stars)
- [Telegram Bot API](https://core.telegram.org/bots/api)
