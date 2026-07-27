import hashlib
import hmac

import pytest

from cas.core.security import (
    verify_hmac_sha256,
    timing_safe_compare,
    generate_secret_path,
    generate_spend_id,
)


class TestTimingSafeCompare:
    def test_equal_strings(self) -> None:
        assert timing_safe_compare("abc123", "abc123") is True

    def test_different_strings(self) -> None:
        assert timing_safe_compare("abc123", "abc124") is False

    def test_different_lengths(self) -> None:
        assert timing_safe_compare("abc", "abcd") is False

    def test_empty_strings(self) -> None:
        assert timing_safe_compare("", "") is True


class TestVerifyHmacSha256:
    def test_valid_signature(self) -> None:
        secret = b"my_secret"
        body = b'{"test": true}'
        expected = hmac.new(secret, body, hashlib.sha256).hexdigest()
        assert verify_hmac_sha256(secret, body, expected) is True

    def test_invalid_signature(self) -> None:
        secret = b"my_secret"
        body = b'{"test": true}'
        assert verify_hmac_sha256(secret, body, "wrong") is False

    def test_empty_signature(self) -> None:
        secret = b"my_secret"
        body = b'{"test": true}'
        assert verify_hmac_sha256(secret, body, "") is False

    def test_tampered_body(self) -> None:
        secret = b"my_secret"
        body = b'{"test": true}'
        expected = hmac.new(secret, body, hashlib.sha256).hexdigest()
        assert verify_hmac_sha256(secret, b'{"test": false}', expected) is False

    def test_wrong_secret(self) -> None:
        body = b'{"test": true}'
        sig = hmac.new(b"correct", body, hashlib.sha256).hexdigest()
        assert verify_hmac_sha256(b"wrong", body, sig) is False


class TestGenerateSecretPath:
    def test_default_length(self) -> None:
        path = generate_secret_path()
        assert len(path) == 32

    def test_custom_length(self) -> None:
        path = generate_secret_path(64)
        assert len(path) == 64

    def test_too_short_raises(self) -> None:
        with pytest.raises(ValueError):
            generate_secret_path(8)

    def test_uniqueness(self) -> None:
        paths = {generate_secret_path() for _ in range(100)}
        assert len(paths) == 100


class TestGenerateSpendId:
    def test_default_length(self) -> None:
        sid = generate_spend_id()
        assert len(sid) == 32

    def test_too_short_raises(self) -> None:
        with pytest.raises(ValueError):
            generate_spend_id(4)

    def test_uniqueness(self) -> None:
        ids = {generate_spend_id() for _ in range(100)}
        assert len(ids) == 100
