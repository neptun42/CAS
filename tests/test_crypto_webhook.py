import hashlib
import hmac
import json
from datetime import datetime, timedelta, timezone

import pytest

from cas.crypto.webhook import CryptoWebhookHandler
from cas.crypto.exceptions import CryptoPayWebhookError
from cas.crypto.models import WebhookUpdate


API_TOKEN = "test_token_12345"
SECRET = hashlib.sha256(API_TOKEN.encode()).digest()


def _make_update_body(
    update_id: int = 1,
    update_type: str = "invoice_paid",
    request_date: datetime | None = None,
) -> bytes:
    if request_date is None:
        request_date = datetime.now(timezone.utc)
    payload = {
        "update_id": update_id,
        "update_type": update_type,
        "request_date": request_date.isoformat(),
        "payload": {
            "invoice_id": 123,
            "hash": "abc123",
            "currency_type": "crypto",
            "asset": "USDT",
            "amount": "5.00",
            "bot_invoice_url": "https://t.me/CryptoBot?start=IVuWde",
            "status": "paid",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "allow_comments": True,
            "allow_anonymous": True,
        },
    }
    return json.dumps(payload).encode()


def _sign(body: bytes) -> str:
    return hmac.new(SECRET, body, hashlib.sha256).hexdigest()


class TestCryptoWebhookHandler:
    def test_valid_signature(self) -> None:
        handler = CryptoWebhookHandler(API_TOKEN)
        body = _make_update_body()
        sig = _sign(body)
        assert handler.verify_signature(body, sig) is True

    def test_invalid_signature(self) -> None:
        handler = CryptoWebhookHandler(API_TOKEN)
        body = _make_update_body()
        assert handler.verify_signature(body, "invalid_signature") is False

    def test_empty_signature(self) -> None:
        handler = CryptoWebhookHandler(API_TOKEN)
        body = _make_update_body()
        assert handler.verify_signature(body, "") is False

    def test_tampered_body(self) -> None:
        handler = CryptoWebhookHandler(API_TOKEN)
        body = _make_update_body()
        sig = _sign(body)
        tampered = body.replace(b"5.00", b"999.00")
        assert handler.verify_signature(tampered, sig) is False

    async def test_process_valid(self) -> None:
        handler = CryptoWebhookHandler(API_TOKEN)
        body = _make_update_body()
        sig = _sign(body)
        update = await handler.process(body, sig)
        assert update.update_id == 1
        assert update.update_type == "invoice_paid"
        assert update.payload.asset == "USDT"

    async def test_process_invalid_signature(self) -> None:
        handler = CryptoWebhookHandler(API_TOKEN)
        body = _make_update_body()
        with pytest.raises(CryptoPayWebhookError, match="Signature verification failed"):
            await handler.process(body, "wrong_signature")

    async def test_process_replay_attack(self) -> None:
        handler = CryptoWebhookHandler(API_TOKEN)
        body = _make_update_body(update_id=42)
        sig = _sign(body)
        await handler.process(body, sig)
        with pytest.raises(CryptoPayWebhookError, match="Duplicate"):
            await handler.process(body, sig)

    async def test_process_old_update(self) -> None:
        handler = CryptoWebhookHandler(API_TOKEN)
        old_date = datetime.now(timezone.utc) - timedelta(minutes=10)
        body = _make_update_body(request_date=old_date)
        sig = _sign(body)
        with pytest.raises(CryptoPayWebhookError, match="too old"):
            await handler.process(body, sig)

    async def test_process_invalid_json(self) -> None:
        handler = CryptoWebhookHandler(API_TOKEN)
        sig = _sign(b"not json")
        with pytest.raises(CryptoPayWebhookError, match="Invalid JSON"):
            await handler.process(b"not json", sig)

    async def test_handler_dispatch(self) -> None:
        handler = CryptoWebhookHandler(API_TOKEN)
        received: list[int] = []

        @handler.on("invoice_paid")
        async def on_paid(update: WebhookUpdate) -> None:
            received.append(update.update_id)

        body = _make_update_body(update_id=99)
        sig = _sign(body)
        await handler.process(body, sig)
        assert received == [99]

    async def test_handler_error_does_not_break_processing(self) -> None:
        handler = CryptoWebhookHandler(API_TOKEN)

        @handler.on("invoice_paid")
        async def failing_handler(update: WebhookUpdate) -> None:
            raise RuntimeError("Handler error")

        body = _make_update_body(update_id=100)
        sig = _sign(body)
        update = await handler.process(body, sig)
        assert update.update_id == 100

    def test_empty_token_raises(self) -> None:
        with pytest.raises(ValueError, match="api_token is required"):
            CryptoWebhookHandler("")
