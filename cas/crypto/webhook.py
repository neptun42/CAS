from __future__ import annotations

import hashlib
import hmac
import logging
from datetime import datetime, timedelta, timezone
from collections import OrderedDict
from typing import Callable, Awaitable

from cas.crypto.exceptions import CryptoPayWebhookError
from cas.crypto.models import WebhookUpdate

logger = logging.getLogger("cas.crypto.webhook")

_MAX_REPLAY_WINDOW = timedelta(minutes=5)
_MAX_SEEN_UPDATES = 10000


class CryptoWebhookHandler:
    """Handles Crypto Pay webhook updates with signature verification and replay protection."""

    def __init__(
        self,
        api_token: str,
        *,
        max_replay_window: timedelta = _MAX_REPLAY_WINDOW,
    ) -> None:
        if not api_token:
            raise ValueError("api_token is required for webhook verification")
        self._secret = hashlib.sha256(api_token.encode()).digest()
        self._max_replay_window = max_replay_window
        self._seen_updates: OrderedDict[int, None] = OrderedDict()
        self._handlers: dict[str, list[Callable[[WebhookUpdate], Awaitable[None]]]] = {}

    def on(
        self, update_type: str
    ) -> Callable[[Callable[[WebhookUpdate], Awaitable[None]]], None]:
        """Decorator to register a handler for a specific update type."""

        def decorator(
            func: Callable[[WebhookUpdate], Awaitable[None]],
        ) -> None:
            self._handlers.setdefault(update_type, []).append(func)

        return decorator

    def verify_signature(self, body: bytes, signature: str) -> bool:
        """Verify the HMAC-SHA256 signature of a webhook request body."""
        if not signature:
            return False
        expected = hmac.new(self._secret, body, hashlib.sha256).hexdigest()
        return hmac.compare_digest(expected, signature)

    def parse_update(self, body: bytes) -> WebhookUpdate:
        """Parse and validate a webhook update from raw body bytes."""
        import json

        try:
            data = json.loads(body)
        except (json.JSONDecodeError, ValueError) as exc:
            raise CryptoPayWebhookError("Invalid JSON in webhook body") from exc

        update = WebhookUpdate.model_validate(data)

        now = datetime.now(timezone.utc)
        request_date = update.request_date
        if request_date.tzinfo is None:
            request_date = request_date.replace(tzinfo=timezone.utc)

        if now - request_date > self._max_replay_window:
            raise CryptoPayWebhookError(
                f"Webhook update is too old (request_date: {request_date.isoformat()})"
            )

        if update.update_id in self._seen_updates:
            raise CryptoPayWebhookError(
                f"Duplicate webhook update_id: {update.update_id}"
            )
        self._seen_updates[update.update_id] = None
        if len(self._seen_updates) > _MAX_SEEN_UPDATES:
            self._seen_updates.popitem(last=False)

        return update

    async def process(self, body: bytes, signature: str) -> WebhookUpdate:
        """Verify, parse, and dispatch a webhook update.

        Returns the parsed WebhookUpdate on success.
        Raises CryptoPayWebhookError on verification or validation failure.
        """
        if not self.verify_signature(body, signature):
            raise CryptoPayWebhookError("Signature verification failed")

        update = self.parse_update(body)

        handlers = self._handlers.get(update.update_type, [])
        for handler in handlers:
            try:
                await handler(update)
            except Exception:
                logger.exception(
                    "Handler error for update_type=%s update_id=%s",
                    update.update_type,
                    update.update_id,
                )

        return update

    def reset_seen_updates(self) -> None:
        """Clear the seen updates cache (for testing or memory management)."""
        self._seen_updates.clear()
