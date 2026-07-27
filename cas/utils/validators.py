from __future__ import annotations

from urllib.parse import urlparse


def validate_amount(amount: float | int | str) -> str:
    """Validate and normalize a payment amount."""
    if isinstance(amount, str):
        try:
            val = float(amount)
        except ValueError as exc:
            raise ValueError(f"Invalid amount: {amount}") from exc
    else:
        val = float(amount)

    if val <= 0:
        raise ValueError("amount must be positive")
    if val > 1e12:
        raise ValueError("amount is too large")

    if isinstance(amount, int):
        return str(amount)
    if isinstance(amount, str):
        return amount
    return str(val)


def validate_string_length(value: str | None, max_len: int, field_name: str) -> None:
    """Validate that a string does not exceed the maximum length."""
    if value is not None and len(value) > max_len:
        raise ValueError(f"{field_name} exceeds maximum length of {max_len}")


def validate_url(url: str, *, require_https: bool = False) -> None:
    """Validate that a URL is well-formed and optionally HTTPS."""
    if not url:
        raise ValueError("URL is required")
    parsed = urlparse(url)
    if not parsed.scheme or not parsed.netloc:
        raise ValueError(f"Invalid URL: {url}")
    if require_https and parsed.scheme != "https":
        raise ValueError(f"URL must use HTTPS: {url}")


def validate_user_id(user_id: int) -> None:
    """Validate a Telegram user ID."""
    if not isinstance(user_id, int) or user_id <= 0:
        raise ValueError("user_id must be a positive integer")


def validate_chat_id(chat_id: int) -> None:
    """Validate a Telegram chat ID."""
    if not isinstance(chat_id, int):
        raise ValueError("chat_id must be an integer")
    if chat_id == 0:
        raise ValueError("chat_id cannot be zero")
