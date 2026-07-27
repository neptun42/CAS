from __future__ import annotations

import logging
from typing import Optional, Union

from aiogram import Bot
from aiogram.types import LabeledPrice

from cas.core.config import CASConfig
from cas.crypto.client import CryptoPayClient
from cas.crypto.models import CryptoAsset, Invoice
from cas.crypto.webhook import CryptoWebhookHandler
from cas.stars.handler import StarsPaymentHandler

logger = logging.getLogger("cas")


class PaymentManager:
    """Unified payment manager combining Crypto and Stars payment methods.

    Provides a single interface for creating invoices, handling webhooks,
    and processing payments through both Crypto Bot API and Telegram Stars.
    """

    def __init__(self, config: CASConfig, bot: Optional[Bot] = None) -> None:
        self._config = config
        self._crypto_client: Optional[CryptoPayClient] = None
        self._crypto_webhook: Optional[CryptoWebhookHandler] = None
        self._stars_handler: Optional[StarsPaymentHandler] = None
        self._bot = bot

    @property
    def crypto(self) -> CryptoPayClient:
        if self._crypto_client is None:
            self._crypto_client = CryptoPayClient(
                api_token=self._config.crypto_pay_token,
                testnet=self._config.crypto_testnet,
            )
        return self._crypto_client

    @property
    def crypto_webhook(self) -> CryptoWebhookHandler:
        if self._crypto_webhook is None:
            self._crypto_webhook = CryptoWebhookHandler(
                api_token=self._config.crypto_pay_token,
            )
        return self._crypto_webhook

    @property
    def stars(self) -> StarsPaymentHandler:
        if self._bot is None:
            raise RuntimeError("Bot instance is required for Stars payments. Pass bot= to PaymentManager.")
        if self._stars_handler is None:
            self._stars_handler = StarsPaymentHandler(self._bot)
        return self._stars_handler

    async def create_crypto_invoice(
        self,
        amount: Union[str, float, int],
        asset: Union[CryptoAsset, str] = CryptoAsset.USDT,
        *,
        description: Optional[str] = None,
        payload: Optional[str] = None,
        paid_btn_name: Optional[Union[PaidButtonName, str]] = None,
        paid_btn_url: Optional[str] = None,
        expires_in: Optional[int] = None,
    ) -> Invoice:
        """Create a cryptocurrency invoice via Crypto Bot."""
        return await self.crypto.create_invoice(
            amount=amount,
            asset=asset,
            description=description,
            payload=payload,
            paid_btn_name=paid_btn_name,
            paid_btn_url=paid_btn_url,
            expires_in=expires_in,
        )

    async def create_stars_invoice(
        self,
        chat_id: int,
        title: str,
        description: str,
        stars_amount: int,
        payload: str,
        *,
        start_parameter: Optional[str] = None,
        photo_url: Optional[str] = None,
    ):
        """Create and send a Telegram Stars invoice."""
        prices = [LabeledPrice(label=title, amount=stars_amount)]
        return await self.stars.send_invoice(
            chat_id=chat_id,
            title=title,
            description=description,
            prices=prices,
            payload=payload,
            start_parameter=start_parameter,
            photo_url=photo_url,
        )

    async def close(self) -> None:
        """Clean up resources."""
        if self._crypto_client is not None:
            await self._crypto_client.close()
