from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class CASConfig:
    """Configuration for C.A.S payment system.

    All secrets should be loaded from environment variables, never hardcoded.
    """

    crypto_pay_token: str = field(default_factory=lambda: os.getenv("CRYPTO_PAY_TOKEN", ""))
    telegram_bot_token: str = field(default_factory=lambda: os.getenv("TELEGRAM_BOT_TOKEN", ""))
    crypto_testnet: bool = field(default_factory=lambda: os.getenv("CRYPTO_TESTNET", "").lower() in ("1", "true", "yes"))
    webhook_secret_path: str = field(default_factory=lambda: os.getenv("WEBHOOK_SECRET_PATH", ""))
    webhook_host: str = field(default_factory=lambda: os.getenv("WEBHOOK_HOST", "0.0.0.0"))
    webhook_port: int = field(default_factory=lambda: int(os.getenv("WEBHOOK_PORT", "8080")))
    webhook_base_url: str = field(default_factory=lambda: os.getenv("WEBHOOK_BASE_URL", ""))

    def validate(self) -> None:
        """Validate that required configuration is present."""
        if not self.crypto_pay_token and not self.telegram_bot_token:
            raise ValueError("At least one of CRYPTO_PAY_TOKEN or TELEGRAM_BOT_TOKEN must be set")

        if self.webhook_base_url and not self.webhook_base_url.startswith("https://"):
            raise ValueError("WEBHOOK_BASE_URL must use HTTPS")

        if self.webhook_port < 1 or self.webhook_port > 65535:
            raise ValueError("WEBHOOK_PORT must be between 1 and 65535")

    @classmethod
    def from_env(cls) -> CASConfig:
        """Create configuration from environment variables."""
        config = cls()
        config.validate()
        return config
