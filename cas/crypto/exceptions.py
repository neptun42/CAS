class CryptoPayError(Exception):
    """Base exception for Crypto Pay API errors."""


class CryptoPayAPIError(CryptoPayError):
    """Raised when the Crypto Pay API returns an error response."""

    def __init__(self, code: int, name: str, message: str = "") -> None:
        self.code = code
        self.name = name
        self.message = message
        super().__init__(f"[{code}] {name}: {message}" if message else f"[{code}] {name}")


class CryptoPayValidationError(CryptoPayError):
    """Raised when input validation fails before sending a request."""


class CryptoPayWebhookError(CryptoPayError):
    """Raised when webhook signature verification fails."""

    def __init__(self, message: str = "Invalid webhook signature") -> None:
        super().__init__(message)
