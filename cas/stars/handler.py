from __future__ import annotations

import logging
from collections import OrderedDict
from typing import Callable, Awaitable, Optional

from aiogram import Bot, Router
from aiogram.types import (
    LabeledPrice,
    Message,
    PreCheckoutQuery,
    SuccessfulPayment,
    InlineKeyboardMarkup,
)

from cas.stars.models import StarsInvoice

logger = logging.getLogger("cas.stars")

STARS_CURRENCY = "XTR"


class StarsPaymentHandler:
    """Handles Telegram Stars payments via Bot API.

    Integrates with aiogram 3.x. Supports:
    - Creating and sending invoices (sendInvoice with currency=XTR)
    - Pre-checkout queries (answerPreCheckoutQuery)
    - Successful payment processing
    - Refunds (refundStarPayment)
    """

    def __init__(self, bot: Bot) -> None:
        self._bot = bot
        self._router = Router(name="cas-stars")
        self._pre_checkout_handlers: list[Callable[[PreCheckoutQuery], Awaitable[bool]]] = []
        self._success_handlers: list[Callable[[Message, SuccessfulPayment], Awaitable[None]]] = []
        self._payload_registry: OrderedDict[str, StarsInvoice] = OrderedDict()
        self._max_payload_registry = 10000
        self._setup_router()

    @property
    def router(self) -> Router:
        return self._router

    def _setup_router(self) -> None:
        @self._router.pre_checkout_query()
        async def _on_pre_checkout(query: PreCheckoutQuery) -> None:
            payload = query.invoice_payload
            invoice = self._payload_registry.get(payload)

            approved = True
            for handler in self._pre_checkout_handlers:
                try:
                    result = await handler(query)
                    if not result:
                        approved = False
                        break
                except Exception:
                    logger.exception("Pre-checkout handler error for payload=%s", payload)
                    approved = False
                    break

            if approved:
                await query.answer(ok=True)
            else:
                await query.answer(
                    ok=False,
                    error_message="Unable to process this payment. Please try again later.",
                )

        @self._router.message(successful_payment=True)
        async def _on_successful_payment(message: Message) -> None:
            payment = message.successful_payment
            if payment is None:
                return

            logger.info(
                "Stars payment received: user_id=%s charge_id=%s amount=%s",
                message.from_user.id if message.from_user else None,
                payment.telegram_payment_charge_id,
                payment.total_amount,
            )

            for handler in self._success_handlers:
                try:
                    await handler(message, payment)
                except Exception:
                    logger.exception(
                        "Success handler error for charge_id=%s",
                        payment.telegram_payment_charge_id,
                    )

    def on_pre_checkout(
        self, func: Callable[[PreCheckoutQuery], Awaitable[bool]]
    ) -> None:
        """Register a pre-checkout handler. Return True to approve, False to reject."""
        self._pre_checkout_handlers.append(func)

    def on_success(
        self, func: Callable[[Message, SuccessfulPayment], Awaitable[None]]
    ) -> None:
        """Register a handler for successful payments."""
        self._success_handlers.append(func)

    async def send_invoice(
        self,
        chat_id: int,
        title: str,
        description: str,
        prices: list[LabeledPrice],
        payload: str,
        *,
        start_parameter: Optional[str] = None,
        photo_url: Optional[str] = None,
        reply_markup: Optional[InlineKeyboardMarkup] = None,
    ) -> Message:
        """Send a Stars invoice to a chat.

        For digital goods, provider_token is empty and currency is XTR.
        Amount in prices should be in Stars (integer, no decimals).
        """
        if not title or len(title) > 32:
            raise ValueError("title must be 1-32 characters")
        if not description or len(description) > 1024:
            raise ValueError("description must be 1-1024 characters")
        if not payload or len(payload) > 4096:
            raise ValueError("payload must be 1-4096 characters")
        if not prices:
            raise ValueError("at least one price item is required")

        for price in prices:
            if price.amount <= 0:
                raise ValueError("price amount must be positive")

        invoice = StarsInvoice(
            title=title,
            description=description,
            prices=[p.model_dump() for p in prices],
            payload=payload,
            start_parameter=start_parameter,
            photo_url=photo_url,
        )
        self._payload_registry[payload] = invoice
        if len(self._payload_registry) > self._max_payload_registry:
            self._payload_registry.popitem(last=False)

        return await self._bot.send_invoice(
            chat_id=chat_id,
            title=title,
            description=description,
            prices=prices,
            payload=payload,
            currency=STARS_CURRENCY,
            provider_token="",
            start_parameter=start_parameter,
            photo_url=photo_url,
            reply_markup=reply_markup,
        )

    async def create_invoice_link(
        self,
        title: str,
        description: str,
        prices: list[LabeledPrice],
        payload: str,
        *,
        start_parameter: Optional[str] = None,
        photo_url: Optional[str] = None,
    ) -> str:
        """Create an invoice link for Stars payment (for inline mode or sharing)."""
        if not title or len(title) > 32:
            raise ValueError("title must be 1-32 characters")
        if not description or len(description) > 1024:
            raise ValueError("description must be 1-1024 characters")
        if not payload or len(payload) > 4096:
            raise ValueError("payload must be 1-4096 characters")
        if not prices:
            raise ValueError("at least one price item is required")

        for price in prices:
            if price.amount <= 0:
                raise ValueError("price amount must be positive")

        return await self._bot.create_invoice_link(
            title=title,
            description=description,
            prices=prices,
            payload=payload,
            currency=STARS_CURRENCY,
            start_parameter=start_parameter,
            photo_url=photo_url,
        )

    async def refund(self, user_id: int, telegram_payment_charge_id: str) -> bool:
        """Refund a Stars payment using the stored charge ID."""
        if user_id <= 0:
            raise ValueError("user_id must be positive")
        if not telegram_payment_charge_id:
            raise ValueError("telegram_payment_charge_id is required")

        try:
            await self._bot.refund_star_payment(
                user_id=user_id,
                telegram_payment_charge_id=telegram_payment_charge_id,
            )
            return True
        except Exception as exc:
            logger.error("Refund failed: user_id=%s charge_id=%s error=%s", user_id, telegram_payment_charge_id, exc)
            return False
