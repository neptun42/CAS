"""Example Telegram bot using C.A.S payment system.

Supports both cryptocurrency payments (via Crypto Bot API)
and Telegram Stars payments.

Requires environment variables:
    TELEGRAM_BOT_TOKEN  - Bot token from @BotFather
    CRYPTO_PAY_TOKEN    - API token from @CryptoBot
    CRYPTO_TESTNET      - Set to "true" for testnet (optional)
    WEBHOOK_BASE_URL    - HTTPS URL for webhooks (optional, for crypto payments)
    WEBHOOK_SECRET_PATH - Secret path for webhook endpoint (optional)
"""

import asyncio
import json
import logging
import os

from aiohttp import web

from cas import (
    CASConfig,
    CryptoPayClient,
    CryptoWebhookHandler,
    PaymentManager,
    StarsPaymentHandler,
    CryptoAsset,
)
from aiogram import Bot, Dispatcher
from aiogram.filters import Command
from aiogram.types import Message, LabeledPrice

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(name)s | %(levelname)s | %(message)s")
logger = logging.getLogger("cas.example")


async def main() -> None:
    config = CASConfig.from_env()

    bot = Bot(token=config.telegram_bot_token)
    dp = Dispatcher()

    manager = PaymentManager(config=config, bot=bot)

    # ── Stars payment handlers ───────────────────────────────

    stars = manager.stars
    dp.include_router(stars.router)

    @stars.on_pre_checkout
    async def on_pre_checkout(query) -> bool:
        logger.info("Pre-checkout: user=%s payload=%s", query.from_user.id, query.invoice_payload)
        return True

    @stars.on_success
    async def on_stars_success(message: Message, payment) -> None:
        logger.info("Stars payment success: user=%s charge=%s stars=%s",
                     message.from_user.id,
                     payment.telegram_payment_charge_id,
                     payment.total_amount)
        await message.answer(
            f"✅ Payment received!\n"
            f"Stars: {payment.total_amount}\n"
            f"Charge ID: {payment.telegram_payment_charge_id}"
        )

    # ── Bot commands ─────────────────────────────────────────

    @dp.message(Command("start"))
    async def cmd_start(message: Message) -> None:
        await message.answer(
            "🤖 C.A.S Payment Bot\n\n"
            "Commands:\n"
            "/buy_crypto — Pay with cryptocurrency (USDT)\n"
            "/buy_stars — Pay with Telegram Stars\n"
            "/balance — Check Crypto Bot balance"
        )

    @dp.message(Command("buy_crypto"))
    async def cmd_buy_crypto(message: Message) -> None:
        invoice = await manager.create_crypto_invoice(
            amount=1.0,
            asset=CryptoAsset.USDT,
            description="Premium subscription (1 USDT)",
            payload=json.dumps({"user_id": message.from_user.id, "product": "premium"}),
            paid_btn_name="openBot",
            paid_btn_url=f"https://t.me/{(await bot.me()).username}",
        )
        await message.answer(
            f"💸 Crypto Invoice created!\n"
            f"Amount: 1 USDT\n"
            f"Pay here: {invoice.bot_invoice_url}"
        )

    @dp.message(Command("buy_stars"))
    async def cmd_buy_stars(message: Message) -> None:
        await manager.create_stars_invoice(
            chat_id=message.chat.id,
            title="Premium Subscription",
            description="Get premium features for 30 days",
            stars_amount=50,
            payload=json.dumps({"user_id": message.from_user.id, "product": "premium_stars"}),
        )

    @dp.message(Command("balance"))
    async def cmd_balance(message: Message) -> None:
        balances = await manager.crypto.get_balance()
        if not balances:
            await message.answer("No balances available.")
            return
        lines = [f"{b.currency}: {b.available}" for b in balances]
        await message.answer("💰 Crypto Bot Balance:\n" + "\n".join(lines))

    # ── Crypto webhook server (optional) ─────────────────────

    webhook_handler = manager.crypto_webhook

    @webhook_handler.on("invoice_paid")
    async def on_crypto_paid(update) -> None:
        logger.info("Crypto invoice paid: id=%s amount=%s %s",
                     update.payload.invoice_id,
                     update.payload.amount,
                     update.payload.asset)
        # Deliver the product here

    async def webhook_handler_fn(request: web.Request) -> web.Response:
        signature = request.headers.get("crypto-pay-api-signature", "")
        body = await request.read()
        try:
            await webhook_handler.process(body, signature)
            return web.Response(status=200)
        except Exception as exc:
            logger.warning("Webhook error: %s", exc)
            return web.Response(status=403)

    app = web.Application()
    secret_path = config.webhook_secret_path or "/crypto-webhook"
    app.router.add_post(secret_path, webhook_handler_fn)

    # ── Start ────────────────────────────────────────────────

    logger.info("Starting C.A.S bot...")

    # Start webhook server for crypto payments
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, host=config.webhook_host, port=config.webhook_port)
    await site.start()
    logger.info("Crypto webhook server on http://%s:%s%s", config.webhook_host, config.webhook_port, secret_path)

    # Start bot polling
    try:
        await dp.start_polling(bot)
    finally:
        await runner.cleanup()
        await manager.close()
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
