from __future__ import annotations

import hashlib
import hmac
import secrets
import string


def timing_safe_compare(a: str, b: str) -> bool:
    """Compare two strings in constant time to prevent timing attacks."""
    return hmac.compare_digest(a.encode(), b.encode())


def verify_hmac_sha256(secret: bytes, body: bytes, signature: str) -> bool:
    """Verify an HMAC-SHA256 signature.

    Args:
        secret: The secret key as bytes.
        body: The message body as bytes.
        signature: The expected signature as a hex string.

    Returns:
        True if the signature matches, False otherwise.
    """
    if not signature:
        return False
    expected = hmac.new(secret, body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)


def generate_secret_path(length: int = 32) -> str:
    """Generate a cryptographically secure random path for webhook URLs."""
    if length < 16:
        raise ValueError("length must be at least 16")
    alphabet = string.ascii_letters + string.digits
    return "".join(secrets.choice(alphabet) for _ in range(length))


def generate_spend_id(length: int = 32) -> str:
    """Generate a unique spend_id for idempotent transfers."""
    if length < 8:
        raise ValueError("length must be at least 8")
    return secrets.token_urlsafe(length)[:length]
